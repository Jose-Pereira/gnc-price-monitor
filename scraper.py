#!/usr/bin/env python3
"""
GNC Price Scraper
Extracts product price from GNC Costa Rica website.
"""

import json
import re
import sys
from pathlib import Path
from requests_html import HTMLSession
from bs4 import BeautifulSoup


def get_page_html(url: str) -> str:
    """
    Fetch HTML content with JavaScript rendering.

    Args:
        url: Product URL to scrape

    Returns:
        HTML content as string

    Raises:
        RuntimeError: If page fetch fails
    """
    try:
        session = HTMLSession()
        response = session.get(url, timeout=30)

        # Render JavaScript (this will download Chromium on first run)
        response.html.render(timeout=30, sleep=2)

        return response.html.html
    except Exception as e:
        raise RuntimeError(f"Failed to fetch page: {str(e)}")


def extract_price(html: str) -> float:
    """
    Extract product price from HTML content.

    Args:
        html: HTML content of product page

    Returns:
        Price in Costa Rican colones as float

    Raises:
        ValueError: If price cannot be found or parsed
    """
    soup = BeautifulSoup(html, 'html.parser')

    # Common price selectors for WooCommerce (GNC uses WooCommerce)
    price_selectors = [
        'span.woocommerce-Price-amount.amount',
        'p.price span.woocommerce-Price-amount',
        'span.woocommerce-Price-amount',
        'p.price',
        'span.price',
        '.product-price',
        'bdi',  # Often wraps price in WooCommerce
    ]

    price_text = None

    # Try each selector
    for selector in price_selectors:
        elements = soup.select(selector)
        for element in elements:
            text = element.get_text(strip=True)
            # Look for Costa Rican colones or numbers
            if '₡' in text or 'CRC' in text or re.search(r'\d{3,}', text):
                price_text = text
                break
        if price_text:
            break

    if not price_text:
        # Fallback: search entire page for price patterns
        text_content = soup.get_text()
        # Look for Costa Rican colones with numbers (prices are usually > 1000)
        matches = re.findall(r'₡\s*([0-9,]+(?:\.[0-9]{2})?)', text_content)
        if matches:
            # Get the first match that looks like a realistic price (> 1000)
            for match in matches:
                clean = match.replace(',', '')
                try:
                    if float(clean) > 1000:
                        price_text = match
                        break
                except ValueError:
                    continue

    if not price_text:
        raise ValueError("Could not find price on page")

    # Clean and parse price
    # Remove currency symbols and spaces
    price_clean = re.sub(r'[^\d,.]', '', price_text)
    # Costa Rica uses comma for thousands, dot for decimals
    # But sometimes it's just the integer part
    price_clean = price_clean.replace(',', '')

    try:
        price = float(price_clean)
        return price
    except ValueError:
        raise ValueError(f"Could not parse price from: {price_text}")


def scrape_gnc_price(url: str) -> dict:
    """
    Main scraping function.

    Args:
        url: Product URL to scrape

    Returns:
        Dictionary with price and metadata
    """
    try:
        html = get_page_html(url)
        price = extract_price(html)

        return {
            'success': True,
            'price': price,
            'currency': 'CRC',
            'url': url
        }
    except Exception as e:
        return {
            'success': False,
            'error': str(e),
            'url': url
        }


def main():
    """CLI interface for testing scraper."""
    if len(sys.argv) > 1:
        url = sys.argv[1]
    else:
        # Load from config
        config_path = Path(__file__).parent / 'config.json'
        if config_path.exists():
            with open(config_path) as f:
                config = json.load(f)
                url = config['product']['url']
        else:
            print("Usage: python scraper.py [URL]")
            print("Or create config.json with product URL")
            sys.exit(1)

    print(f"Scraping: {url}")
    print("(This may take a moment on first run to download Chromium...)")
    result = scrape_gnc_price(url)

    if result['success']:
        print(f"✓ Price: ₡{result['price']:,.2f} {result['currency']}")
    else:
        print(f"✗ Error: {result['error']}")
        sys.exit(1)


if __name__ == '__main__':
    main()
