"""Audit logging for all scraping requests."""

import json
from datetime import datetime
from typing import Dict, Any, Optional
from pathlib import Path
from src.config import ServerConfig


class AuditLogger:
    """Logger for auditing all scraping operations."""
    
    def __init__(self, config: ServerConfig):
        """
        Initialize the audit logger.
        
        Args:
            config: Server configuration with audit log path
        """
        self.log_path = Path(config.audit_log_path)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
    
    def log_request(
        self,
        tool_name: str,
        url: str,
        status: str,
        error_code: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Log a scraping request.
        
        Args:
            tool_name: Name of the tool used (scrape_page, extract_links, etc.)
            url: URL that was scraped
            status: Status of the request (success, error, blocked)
            error_code: Optional error code if request failed
            metadata: Optional additional metadata
        """
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "tool": tool_name,
            "url": url,
            "status": status,
            "error_code": error_code,
            "metadata": metadata or {}
        }
        
        # Append to log file (thread-safe write)
        try:
            with open(self.log_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(log_entry) + "\n")
        except Exception as e:
            # Don't fail the request if logging fails
            import sys
            print(f"Warning: Failed to write audit log: {e}", file=sys.stderr)


# Global audit logger instance (will be initialized with config)
_audit_logger: Optional[AuditLogger] = None


def get_audit_logger(config: ServerConfig) -> AuditLogger:
    """Get the global audit logger instance."""
    global _audit_logger
    if _audit_logger is None:
        _audit_logger = AuditLogger(config)
    return _audit_logger

