"""Scraping engine with static HTTP and Playwright fallback."""

import httpx
from typing import Optional, Dict, Any, Tuple
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright, Browser, Page, TimeoutError as PlaywrightTimeout
from src.config import ServerConfig, DomainConfig
from src.errors import ErrorCodes, create_error, ScrapingError


class ScrapingEngine:
    """Engine for scraping web pages with static and dynamic fallback."""
    
    def __init__(self, config: ServerConfig):
        """
        Initialize the scraping engine.
        
        Args:
            config: Server configuration
        """
        self.config = config
        self._browser: Optional[Browser] = None
        self._playwright = None
    
    def _get_user_agent(self, user_agent_type: str = "default") -> str:
        """
        Get user agent string based on type.
        
        Args:
            user_agent_type: Type of user agent to use
            
        Returns:
            User agent string
        """
        user_agents = {
            "default": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "mobile": "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1",
            "bot": "MCP-WebScraper/1.0"
        }
        return user_agents.get(user_agent_type, user_agents["default"])
    
    def _fetch_static(self, url: str, timeout: int, user_agent: str) -> Tuple[Optional[str], Optional[ScrapingError]]:
        """
        Fetch page using static HTTP request.
        
        Args:
            url: URL to fetch
            timeout: Request timeout in seconds
            user_agent: User agent string
            
        Returns:
            Tuple of (HTML content or None, error or None)
        """
        try:
            headers = {
                "User-Agent": user_agent,
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.5",
                "Accept-Encoding": "gzip, deflate",
                "Connection": "keep-alive"
            }
            
            with httpx.Client(timeout=timeout, follow_redirects=True) as client:
                response = client.get(url, headers=headers)
                response.raise_for_status()
                
                # Check content length
                content_length = len(response.content)
                if content_length > self.config.max_content_length:
                    return None, create_error(
                        ErrorCodes.CONTENT_TOO_LARGE,
                        f"Content too large: {content_length} bytes (max: {self.config.max_content_length})",
                        {"content_length": content_length, "max_length": self.config.max_content_length}
                    )
                
                # Check if content is blocked or requires JS
                content_type = response.headers.get("content-type", "").lower()
                if "text/html" not in content_type:
                    return None, create_error(
                        ErrorCodes.CONTENT_BLOCKED,
                        f"Content type not HTML: {content_type}",
                        {"content_type": content_type}
                    )
                
                return response.text, None
                
        except httpx.TimeoutException:
            return None, create_error(
                ErrorCodes.TIMEOUT,
                f"Request timed out after {timeout} seconds",
                {"timeout": timeout, "url": url}
            )
        except httpx.HTTPStatusError as e:
            return None, create_error(
                ErrorCodes.CONTENT_BLOCKED,
                f"HTTP error {e.response.status_code}: {e.response.reason_phrase}",
                {"status_code": e.response.status_code, "url": url}
            )
        except Exception as e:
            return None, create_error(
                ErrorCodes.NETWORK_ERROR,
                f"Network error: {str(e)}",
                {"error": str(e), "url": url}
            )
    
    def _fetch_dynamic(self, url: str, timeout: int, user_agent: str) -> Tuple[Optional[str], Optional[ScrapingError]]:
        """
        Fetch page using Playwright (headless browser).
        
        Args:
            url: URL to fetch
            timeout: Request timeout in seconds
            user_agent: User agent string
            
        Returns:
            Tuple of (HTML content or None, error or None)
        """
        try:
            # Initialize Playwright if not already done
            if self._playwright is None:
                self._playwright = sync_playwright().start()
            
            if self._browser is None:
                self._browser = self._playwright.chromium.launch(headless=True)
            
            # Create new page
            page: Page = self._browser.new_page()
            page.set_extra_http_headers({"User-Agent": user_agent})
            
            try:
                # Navigate to URL
                page.goto(url, wait_until="domcontentloaded", timeout=timeout * 1000)
                
                # Wait a bit for dynamic content
                page.wait_for_timeout(2000)
                
                # Get page content
                html = page.content()
                
                # Check content length
                content_length = len(html.encode("utf-8"))
                if content_length > self.config.max_content_length:
                    return None, create_error(
                        ErrorCodes.CONTENT_TOO_LARGE,
                        f"Content too large: {content_length} bytes (max: {self.config.max_content_length})",
                        {"content_length": content_length, "max_length": self.config.max_content_length}
                    )
                
                return html, None
                
            finally:
                page.close()
                
        except PlaywrightTimeout:
            return None, create_error(
                ErrorCodes.TIMEOUT,
                f"Playwright timeout after {timeout} seconds",
                {"timeout": timeout, "url": url}
            )
        except Exception as e:
            return None, create_error(
                ErrorCodes.NETWORK_ERROR,
                f"Playwright error: {str(e)}",
                {"error": str(e), "url": url}
            )
    
    def scrape_page(
        self,
        url: str,
        domain_config: DomainConfig,
        timeout: Optional[int] = None,
        user_agent_type: Optional[str] = None
    ) -> Tuple[Optional[BeautifulSoup], Optional[ScrapingError]]:
        """
        Scrape a page, trying static first, then falling back to Playwright.
        
        Args:
            url: URL to scrape
            domain_config: Domain configuration
            timeout: Optional timeout override
            user_agent_type: Optional user agent type override
            
        Returns:
            Tuple of (BeautifulSoup object or None, error or None)
        """
        timeout = timeout or self.config.default_timeout
        user_agent_type = user_agent_type or domain_config.user_agent
        user_agent = self._get_user_agent(user_agent_type)
        
        # Try static first (unless domain requires JS)
        if not domain_config.requires_js:
            html, error = self._fetch_static(url, timeout, user_agent)
            if html and not error:
                try:
                    soup = BeautifulSoup(html, "lxml")
                    return soup, None
                except Exception as e:
                    # If parsing fails, try dynamic
                    pass
        
        # Fallback to dynamic (Playwright)
        html, error = self._fetch_dynamic(url, timeout, user_agent)
        if html and not error:
            try:
                soup = BeautifulSoup(html, "lxml")
                return soup, None
            except Exception as e:
                return None, create_error(
                    ErrorCodes.PARSING_ERROR,
                    f"Failed to parse HTML: {str(e)}",
                    {"error": str(e), "url": url}
                )
        
        # Return error if both methods failed
        return None, error or create_error(
            ErrorCodes.NETWORK_ERROR,
            "Both static and dynamic scraping failed",
            {"url": url}
        )
    
    def cleanup(self) -> None:
        """Clean up browser resources."""
        if self._browser:
            self._browser.close()
            self._browser = None
        if self._playwright:
            self._playwright.stop()
            self._playwright = None

