"""Tool implementations for the MCP server."""

from typing import Dict, Any, List, Optional
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from src.config import ServerConfig, DomainConfig
from src.scraper import ScrapingEngine
from src.validators import validate_url, normalize_url, is_same_domain
from src.parsers import parse_by_intent, ContentParser
from src.cache import get_cache
from src.rate_limiter import get_rate_limiter
from src.audit_logger import get_audit_logger
from src.errors import ErrorCodes, create_error, ScrapingError


class ToolHandler:
    """Base class for tool handlers."""
    
    def __init__(self, config: ServerConfig, scraper: ScrapingEngine):
        """
        Initialize tool handler.
        
        Args:
            config: Server configuration
            scraper: Scraping engine instance
        """
        self.config = config
        self.scraper = scraper
        self.cache = get_cache(config)
        self.rate_limiter = get_rate_limiter()
        self.audit_logger = get_audit_logger(config)


class ScrapePageTool(ToolHandler):
    """Tool for scraping a page and returning cleaned DOM snapshot."""
    
    def execute(
        self,
        url: str,
        timeout: Optional[int] = None,
        user_agent_type: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Scrape a page and return cleaned DOM snapshot.
        
        Args:
            url: URL to scrape
            timeout: Optional timeout in seconds
            user_agent_type: Optional user agent type
            
        Returns:
            Dictionary with page metadata and cleaned content
        """
        # Validate URL
        error, domain_config = validate_url(url, self.config)
        if error:
            self.audit_logger.log_request("scrape_page", url, "error", error.error_code)
            raise error
        
        # Check rate limit
        if not self.rate_limiter.is_allowed(domain_config):
            error = create_error(
                ErrorCodes.RATE_LIMIT_EXCEEDED,
                f"Rate limit exceeded for domain: {domain_config.domain}",
                {"domain": domain_config.domain, "limit": domain_config.rate_limit_per_minute}
            )
            self.audit_logger.log_request("scrape_page", url, "error", error.error_code)
            raise error
        
        # Check cache
        cache_key = f"scrape_page:{url}:{timeout}:{user_agent_type}"
        cached = self.cache.get(cache_key)
        if cached:
            self.audit_logger.log_request("scrape_page", url, "success", metadata={"cached": True})
            return cached
        
        # Scrape page
        soup, error = self.scraper.scrape_page(url, domain_config, timeout, user_agent_type)
        if error:
            self.audit_logger.log_request("scrape_page", url, "error", error.error_code)
            raise error
        
        # Clean DOM: remove scripts, styles, and non-content elements
        for element in soup(["script", "style", "noscript", "iframe", "embed", "object"]):
            element.decompose()
        
        # Extract metadata
        title = soup.find("title")
        title_text = title.get_text(strip=True) if title else ""
        
        meta_desc = soup.find("meta", attrs={"name": "description"})
        description = meta_desc.get("content", "") if meta_desc else ""
        
        # Get clean HTML
        clean_html = str(soup)
        
        # Build response
        result = {
            "url": url,
            "title": title_text,
            "description": description,
            "content_length": len(clean_html),
            "cleaned_html": clean_html,
            "text_content": ContentParser.extract_clean_text(soup),
            "metadata": {
                "domain": domain_config.domain,
                "requires_js": domain_config.requires_js,
                "user_agent_type": user_agent_type or domain_config.user_agent
            }
        }
        
        # Cache result
        self.cache.set(cache_key, result)
        
        self.audit_logger.log_request("scrape_page", url, "success", metadata={"cached": False})
        return result


class ExtractLinksTool(ToolHandler):
    """Tool for extracting and normalizing links from a page."""
    
    def execute(
        self,
        url: str,
        domain_filter: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Extract all links from a page.
        
        Args:
            url: URL to extract links from
            domain_filter: Optional domain to filter links (default: same domain)
            
        Returns:
            Dictionary with list of canonical URLs
        """
        # Validate URL
        error, domain_config = validate_url(url, self.config)
        if error:
            self.audit_logger.log_request("extract_links", url, "error", error.error_code)
            raise error
        
        # Check rate limit
        if not self.rate_limiter.is_allowed(domain_config):
            error = create_error(
                ErrorCodes.RATE_LIMIT_EXCEEDED,
                f"Rate limit exceeded for domain: {domain_config.domain}",
                {"domain": domain_config.domain}
            )
            self.audit_logger.log_request("extract_links", url, "error", error.error_code)
            raise error
        
        # Check cache
        cache_key = f"extract_links:{url}:{domain_filter}"
        cached = self.cache.get(cache_key)
        if cached:
            self.audit_logger.log_request("extract_links", url, "success", metadata={"cached": True})
            return cached
        
        # Scrape page
        soup, error = self.scraper.scrape_page(url, domain_config)
        if error:
            self.audit_logger.log_request("extract_links", url, "error", error.error_code)
            raise error
        
        # Extract all links
        links = []
        seen = set()
        
        for anchor in soup.find_all("a", href=True):
            href = anchor.get("href", "").strip()
            if not href or href.startswith("#") or href.startswith("javascript:"):
                continue
            
            # Normalize URL
            normalized = normalize_url(href, url)
            
            # Deduplicate
            if normalized in seen:
                continue
            seen.add(normalized)
            
            # Filter by domain if specified
            if domain_filter:
                if not is_same_domain(normalized, f"https://{domain_filter}"):
                    continue
            else:
                # Default: same domain only
                if not is_same_domain(normalized, url):
                    continue
            
            # Validate filtered links are still in allow list
            link_error, link_domain_config = validate_url(normalized, self.config)
            if link_error:
                continue  # Skip links not in allow list
            
            links.append({
                "url": normalized,
                "text": anchor.get_text(strip=True),
                "domain": link_domain_config.domain
            })
        
        result = {
            "url": url,
            "links": links,
            "count": len(links),
            "metadata": {
                "domain_filter": domain_filter or domain_config.domain
            }
        }
        
        # Cache result
        self.cache.set(cache_key, result)
        
        self.audit_logger.log_request("extract_links", url, "success", metadata={"count": len(links)})
        return result


class ExtractTextTool(ToolHandler):
    """Tool for extracting structured text based on intent."""
    
    def execute(
        self,
        url: str,
        extraction_intent: str
    ) -> Dict[str, Any]:
        """
        Extract structured text based on extraction intent.
        
        Args:
            url: URL to extract from
            extraction_intent: Intent for extraction (pricing, product_features, headings, text)
            
        Returns:
            Dictionary with structured data matching intent schema
        """
        # Validate URL
        error, domain_config = validate_url(url, self.config)
        if error:
            self.audit_logger.log_request("extract_text", url, "error", error.error_code)
            raise error
        
        # Check rate limit
        if not self.rate_limiter.is_allowed(domain_config):
            error = create_error(
                ErrorCodes.RATE_LIMIT_EXCEEDED,
                f"Rate limit exceeded for domain: {domain_config.domain}",
                {"domain": domain_config.domain}
            )
            self.audit_logger.log_request("extract_text", url, "error", error.error_code)
            raise error
        
        # Check cache
        cache_key = f"extract_text:{url}:{extraction_intent}"
        cached = self.cache.get(cache_key)
        if cached:
            self.audit_logger.log_request("extract_text", url, "success", metadata={"cached": True, "intent": extraction_intent})
            return cached
        
        # Scrape page
        soup, error = self.scraper.scrape_page(url, domain_config)
        if error:
            self.audit_logger.log_request("extract_text", url, "error", error.error_code)
            raise error
        
        # Parse by intent
        try:
            extracted_data = parse_by_intent(soup, extraction_intent)
        except ScrapingError as e:
            self.audit_logger.log_request("extract_text", url, "error", e.error_code)
            raise
        
        result = {
            "url": url,
            "intent": extraction_intent,
            "data": extracted_data,
            "metadata": {
                "domain": domain_config.domain
            }
        }
        
        # Cache result
        self.cache.set(cache_key, result)
        
        self.audit_logger.log_request("extract_text", url, "success", metadata={"intent": extraction_intent})
        return result

