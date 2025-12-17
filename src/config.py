"""Configuration management for the MCP server."""

from typing import List, Dict, Any
from pydantic import BaseModel, Field


class DomainConfig(BaseModel):
    """Configuration for an allowed domain."""
    domain: str = Field(..., description="Domain name (e.g., 'example.com')")
    rate_limit_per_minute: int = Field(default=10, description="Requests per minute allowed")
    requires_js: bool = Field(default=False, description="Whether domain requires JavaScript rendering")
    user_agent: str = Field(default="default", description="User agent type to use")


class ServerConfig(BaseModel):
    """Main server configuration."""
    allowed_domains: List[DomainConfig] = Field(
        default_factory=list,
        description="List of allowed domains for scraping"
    )
    default_timeout: int = Field(default=30, description="Default timeout in seconds")
    cache_ttl: int = Field(default=3600, description="Cache TTL in seconds")
    max_content_length: int = Field(default=10 * 1024 * 1024, description="Max content length in bytes (10MB)")
    audit_log_path: str = Field(default="audit.log", description="Path to audit log file")


# Example domain configuration
EXAMPLE_DOMAINS = [
    DomainConfig(
        domain="example.com",
        rate_limit_per_minute=10,
        requires_js=False,
        user_agent="default"
    ),
    DomainConfig(
        domain="docs.example.com",
        rate_limit_per_minute=5,
        requires_js=True,
        user_agent="default"
    )
]


def load_config() -> ServerConfig:
    """Load server configuration."""
    # In production, this would load from environment variables or config file
    return ServerConfig(
        allowed_domains=EXAMPLE_DOMAINS,
        default_timeout=30,
        cache_ttl=3600,
        max_content_length=10 * 1024 * 1024,
        audit_log_path="audit.log"
    )

