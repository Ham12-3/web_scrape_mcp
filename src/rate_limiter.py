"""Per-domain rate limiting implementation."""

from datetime import datetime, timedelta
from typing import Dict, List
from collections import defaultdict
from src.config import DomainConfig


class RateLimiter:
    """Rate limiter that tracks requests per domain."""
    
    def __init__(self):
        """Initialize the rate limiter."""
        # Store timestamps of requests per domain
        self._requests: Dict[str, List[datetime]] = defaultdict(list)
    
    def is_allowed(self, domain_config: DomainConfig) -> bool:
        """
        Check if a request is allowed for the given domain.
        
        Args:
            domain_config: Domain configuration with rate limit settings
            
        Returns:
            True if request is allowed, False if rate limit exceeded
        """
        now = datetime.now()
        domain = domain_config.domain
        limit = domain_config.rate_limit_per_minute
        
        # Clean old requests (older than 1 minute)
        cutoff = now - timedelta(minutes=1)
        self._requests[domain] = [
            req_time for req_time in self._requests[domain]
            if req_time > cutoff
        ]
        
        # Check if limit exceeded
        if len(self._requests[domain]) >= limit:
            return False
        
        # Record this request
        self._requests[domain].append(now)
        return True
    
    def get_remaining_requests(self, domain_config: DomainConfig) -> int:
        """
        Get remaining requests for a domain in the current window.
        
        Args:
            domain_config: Domain configuration
            
        Returns:
            Number of remaining requests
        """
        now = datetime.now()
        domain = domain_config.domain
        limit = domain_config.rate_limit_per_minute
        
        # Clean old requests
        cutoff = now - timedelta(minutes=1)
        self._requests[domain] = [
            req_time for req_time in self._requests[domain]
            if req_time > cutoff
        ]
        
        return max(0, limit - len(self._requests[domain]))


# Global rate limiter instance
_rate_limiter = RateLimiter()


def get_rate_limiter() -> RateLimiter:
    """Get the global rate limiter instance."""
    return _rate_limiter

