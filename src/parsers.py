"""Content parsers for extracting structured data based on intent."""

from typing import Dict, Any, List, Optional
from bs4 import BeautifulSoup, Tag
from src.errors import ErrorCodes, create_error, ScrapingError


class ContentParser:
    """Parser for extracting structured content from HTML."""
    
    @staticmethod
    def extract_headings(soup: BeautifulSoup) -> List[Dict[str, str]]:
        """
        Extract all headings (h1-h6) from the page.
        
        Args:
            soup: BeautifulSoup object
            
        Returns:
            List of heading dictionaries with level and text
        """
        headings = []
        for tag in soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6"]):
            level = int(tag.name[1])  # Extract number from h1, h2, etc.
            text = tag.get_text(strip=True)
            if text:
                headings.append({
                    "level": level,
                    "text": text,
                    "tag": tag.name
                })
        return headings
    
    @staticmethod
    def extract_pricing(soup: BeautifulSoup) -> Dict[str, Any]:
        """
        Extract pricing information from the page.
        
        Uses rule-based heuristics to find prices.
        
        Args:
            soup: BeautifulSoup object
            
        Returns:
            Dictionary with pricing information
        """
        result = {
            "prices": [],
            "currency": None,
            "discounts": []
        }
        
        # Common price selectors
        price_selectors = [
            "[class*='price']",
            "[class*='cost']",
            "[id*='price']",
            "[data-price]",
            ".price",
            ".cost"
        ]
        
        # Find all potential price elements
        for selector in price_selectors:
            elements = soup.select(selector)
            for elem in elements:
                text = elem.get_text(strip=True)
                # Look for currency symbols and numbers
                import re
                # Match patterns like $99.99, €50, £29.99, 99.99 USD
                price_pattern = r'[\$€£¥]?\s*(\d+[.,]\d{2}|\d+)\s*([A-Z]{3})?'
                matches = re.findall(price_pattern, text)
                if matches:
                    for match in matches:
                        amount = match[0].replace(",", ".")
                        currency = match[1] if match[1] else (
                            "$" if "$" in text else
                            "€" if "€" in text else
                            "£" if "£" in text else
                            "¥" if "¥" in text else
                            "USD"
                        )
                        result["prices"].append({
                            "amount": float(amount),
                            "currency": currency,
                            "text": text
                        })
        
        # Deduplicate prices
        seen = set()
        unique_prices = []
        for price in result["prices"]:
            key = (price["amount"], price["currency"])
            if key not in seen:
                seen.add(key)
                unique_prices.append(price)
        result["prices"] = unique_prices[:10]  # Limit to 10 prices
        
        return result
    
    @staticmethod
    def extract_product_features(soup: BeautifulSoup) -> Dict[str, Any]:
        """
        Extract product features from the page.
        
        Args:
            soup: BeautifulSoup object
            
        Returns:
            Dictionary with product features
        """
        result = {
            "features": [],
            "specifications": {},
            "description": None
        }
        
        # Look for common feature list patterns
        feature_selectors = [
            "ul.features",
            "ul[class*='feature']",
            ".product-features",
            ".specs",
            "[class*='specification']"
        ]
        
        for selector in feature_selectors:
            lists = soup.select(selector)
            for ul in lists:
                items = ul.find_all("li")
                for item in items:
                    text = item.get_text(strip=True)
                    if text and len(text) > 3:
                        result["features"].append(text)
        
        # Look for description
        desc_selectors = [
            "[class*='description']",
            ".product-description",
            "meta[name='description']"
        ]
        
        for selector in desc_selectors:
            elem = soup.select_one(selector)
            if elem:
                if elem.name == "meta":
                    result["description"] = elem.get("content", "")
                else:
                    result["description"] = elem.get_text(strip=True)
                if result["description"]:
                    break
        
        # Limit features
        result["features"] = result["features"][:20]
        
        return result
    
    @staticmethod
    def extract_clean_text(soup: BeautifulSoup) -> str:
        """
        Extract clean, readable text from the page.
        
        Removes scripts, styles, and other non-content elements.
        
        Args:
            soup: BeautifulSoup object
            
        Returns:
            Clean text content
        """
        # Remove script and style elements
        for script in soup(["script", "style", "nav", "footer", "header", "aside"]):
            script.decompose()
        
        # Get text
        text = soup.get_text(separator="\n", strip=True)
        
        # Clean up whitespace
        lines = [line.strip() for line in text.split("\n") if line.strip()]
        return "\n".join(lines)


def parse_by_intent(soup: BeautifulSoup, intent: str) -> Dict[str, Any]:
    """
    Parse content based on extraction intent.
    
    Args:
        soup: BeautifulSoup object
        intent: Extraction intent (pricing, product_features, headings, etc.)
        
    Returns:
        Structured data matching the intent schema
        
    Raises:
        ScrapingError if intent is invalid
    """
    parser = ContentParser()
    
    intent_map = {
        "pricing": parser.extract_pricing,
        "product_features": parser.extract_product_features,
        "headings": parser.extract_headings,
        "text": lambda s: {"text": parser.extract_clean_text(s)}
    }
    
    if intent not in intent_map:
        raise create_error(
            ErrorCodes.INVALID_INTENT,
            f"Invalid extraction intent: {intent}",
            {"intent": intent, "valid_intents": list(intent_map.keys())}
        )
    
    try:
        return intent_map[intent](soup)
    except Exception as e:
        raise create_error(
            ErrorCodes.EXTRACTION_FAILED,
            f"Failed to extract content with intent '{intent}': {str(e)}",
            {"intent": intent, "error": str(e)}
        )

