"""URL and domain validation logic."""

from urllib.parse import urlparse, urljoin
from typing import Optional, Tuple
from src.config import ServerConfig, DomainConfig
from src.errors import ErrorCodes, create_error, ScrapingError


def validate_url(url: str, config: ServerConfig) -> Tuple[Optional[ScrapingError], Optional[DomainConfig]]:
    """
    Validate URL against allow list and return domain config if valid.
    
    Args:
        url: URL to validate
        config: Server configuration with allowed domains
        
    Returns:
        Tuple of (error if invalid, domain_config if valid)
    """
    try:
        parsed = urlparse(url)
        
        # Check if URL is valid
        if not parsed.scheme or not parsed.netloc:
            return create_error(
                ErrorCodes.INVALID_URL,
                f"Invalid URL format: {url}",
                {"url": url}
            ), None
        
        # Only allow http and https
        if parsed.scheme not in ["http", "https"]:
            return create_error(
                ErrorCodes.INVALID_URL,
                f"Only HTTP and HTTPS URLs are allowed, got: {parsed.scheme}",
                {"scheme": parsed.scheme, "url": url}
            ), None
        
        # Extract domain (handle subdomains)
        domain = parsed.netloc.lower()
        if domain.startswith("www."):
            domain = domain[4:]
        
        # Check against allow list
        domain_config = None
        for allowed in config.allowed_domains:
            allowed_domain = allowed.domain.lower()
            if allowed_domain.startswith("www."):
                allowed_domain = allowed_domain[4:]
            
            # Exact match or subdomain match
            if domain == allowed_domain or domain.endswith(f".{allowed_domain}"):
                domain_config = allowed
                break
        
        if domain_config is None:
            return create_error(
                ErrorCodes.DOMAIN_NOT_ALLOWED,
                f"Domain '{domain}' is not in the allow list",
                {"domain": domain, "url": url}
            ), None
        
        return None, domain_config
        
    except Exception as e:
        return create_error(
            ErrorCodes.INVALID_URL,
            f"Error parsing URL: {str(e)}",
            {"url": url, "error": str(e)}
        ), None


def normalize_url(url: str, base_url: Optional[str] = None) -> str:
    """
    Normalize URL by removing tracking parameters and making it canonical.
    
    Args:
        url: URL to normalize
        base_url: Optional base URL for relative URLs
        
    Returns:
        Normalized URL
    """
    try:
        # Handle relative URLs
        if base_url and not url.startswith(("http://", "https://")):
            url = urljoin(base_url, url)
        
        parsed = urlparse(url)
        
        # Remove common tracking parameters
        tracking_params = {
            "utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content",
            "fbclid", "gclid", "ref", "source", "campaign", "affiliate",
            "_ga", "_gid", "mc_cid", "mc_eid"
        }
        
        # Parse query parameters
        from urllib.parse import parse_qs, urlencode
        query_params = parse_qs(parsed.query, keep_blank_values=True)
        
        # Remove tracking parameters
        cleaned_params = {
            k: v for k, v in query_params.items()
            if k.lower() not in tracking_params
        }
        
        # Reconstruct URL
        new_query = urlencode(cleaned_params, doseq=True)
        normalized = parsed._replace(query=new_query, fragment="").geturl()
        
        # Remove trailing slash for consistency (except for root)
        if normalized.endswith("/") and len(parsed.path) > 1:
            normalized = normalized[:-1]
        
        return normalized
        
    except Exception:
        # If normalization fails, return original URL
        return url


def is_same_domain(url1: str, url2: str) -> bool:
    """
    Check if two URLs belong to the same domain.
    
    Args:
        url1: First URL
        url2: Second URL
        
    Returns:
        True if same domain, False otherwise
    """
    try:
        domain1 = urlparse(url1).netloc.lower()
        domain2 = urlparse(url2).netloc.lower()
        
        # Remove www. prefix for comparison
        if domain1.startswith("www."):
            domain1 = domain1[4:]
        if domain2.startswith("www."):
            domain2 = domain2[4:]
        
        return domain1 == domain2
    except Exception:
        return False

