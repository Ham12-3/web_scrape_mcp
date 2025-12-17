"""Caching implementation for scraped content."""

from typing import Optional, Any
from datetime import datetime, timedelta
from cachetools import TTLCache
from src.config import ServerConfig


class ScrapeCache:
    """Cache for scraped page content with TTL."""
    
    def __init__(self, config: ServerConfig):
        """
        Initialize the cache.
        
        Args:
            config: Server configuration with cache settings
        """
        # Use TTLCache which automatically expires entries
        self._cache: TTLCache[str, Any] = TTLCache(
            maxsize=1000,  # Maximum number of cached items
            ttl=config.cache_ttl
        )
    
    def get(self, url: str) -> Optional[Any]:
        """
        Get cached content for a URL.
        
        Args:
            url: URL to look up
            
        Returns:
            Cached content if found and not expired, None otherwise
        """
        return self._cache.get(url)
    
    def set(self, url: str, content: Any) -> None:
        """
        Cache content for a URL.
        
        Args:
            url: URL to cache
            content: Content to cache
        """
        self._cache[url] = content
    
    def clear(self) -> None:
        """Clear all cached content."""
        self._cache.clear()
    
    def size(self) -> int:
        """Get current cache size."""
        return len(self._cache)


# Global cache instance (will be initialized with config)
_cache: Optional[ScrapeCache] = None


def get_cache(config: ServerConfig) -> ScrapeCache:
    """Get the global cache instance."""
    global _cache
    if _cache is None:
        _cache = ScrapeCache(config)
    return _cache

