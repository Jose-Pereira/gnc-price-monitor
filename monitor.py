#!/usr/bin/env python3
"""
GNC Price Monitor
Main orchestrator script that checks prices, records history, and sends notifications.
"""

import json
import csv
import logging
import requests
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict
from dotenv import load_dotenv
import os

# Import local scraper
from scraper import scrape_gnc_price


# Setup paths
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / 'data'
LOGS_DIR = BASE_DIR / 'logs'
CONFIG_FILE = BASE_DIR / 'config.json'
ENV_FILE = BASE_DIR / '.env'
PRICE_HISTORY_FILE = DATA_DIR / 'price_history.csv'

# Ensure directories exist
DATA_DIR.mkdir(exist_ok=True)
LOGS_DIR.mkdir(exist_ok=True)

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOGS_DIR / 'monitor.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def load_config() -> dict:
    """Load configuration from config.json."""
    if not CONFIG_FILE.exists():
        raise FileNotFoundError(f"Config file not found: {CONFIG_FILE}")

    with open(CONFIG_FILE) as f:
        return json.load(f)


def get_last_price() -> Optional[float]:
    """
    Get the last recorded price from price history CSV.

    Returns:
        Last price as float, or None if no history exists
    """
    if not PRICE_HISTORY_FILE.exists():
        return None

    try:
        with open(PRICE_HISTORY_FILE, 'r') as f:
            reader = csv.DictReader(f)
            rows = list(reader)
            if rows:
                # Get the most recent successful entry
                for row in reversed(rows):
                    if row['status'] == 'success' and row['price_colones']:
                        return float(row['price_colones'])
        return None
    except Exception as e:
        logger.error(f"Error reading price history: {e}")
        return None


def save_price_record(price: float, previous_price: Optional[float], status: str = 'success', error: str = ''):
    """
    Save price record to CSV history.

    Args:
        price: Current price
        previous_price: Previous price (can be None)
        status: 'success' or 'error'
        error: Error message if status is 'error'
    """
    # Create CSV with headers if it doesn't exist
    file_exists = PRICE_HISTORY_FILE.exists()

    with open(PRICE_HISTORY_FILE, 'a', newline='') as f:
        fieldnames = ['timestamp', 'price_colones', 'previous_price', 'change_amount',
                      'change_percent', 'status', 'error']
        writer = csv.DictWriter(f, fieldnames=fieldnames)

        if not file_exists:
            writer.writeheader()

        # Calculate changes
        change_amount = ''
        change_percent = ''
        if previous_price is not None and price is not None:
            change_amount = f"{price - previous_price:.2f}"
            if previous_price > 0:
                change_percent = f"{((price - previous_price) / previous_price * 100):.2f}"

        writer.writerow({
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'price_colones': f"{price:.2f}" if price else '',
            'previous_price': f"{previous_price:.2f}" if previous_price else '',
            'change_amount': change_amount,
            'change_percent': change_percent,
            'status': status,
            'error': error
        })


def send_slack_notification(product_name: str, old_price: float, new_price: float, savings: float, savings_pct: float):
    """
    Send Slack notification about price drop.

    Args:
        product_name: Name of the product
        old_price: Previous price
        new_price: Current price
        savings: Amount saved
        savings_pct: Percentage saved
    """
    # Load environment variables
    load_dotenv(ENV_FILE)
    webhook_url = os.getenv('SLACK_WEBHOOK_URL')

    if not webhook_url:
        logger.warning("SLACK_WEBHOOK_URL not found in .env file. Skipping notification.")
        return

    # Format message
    message = {
        "blocks": [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": "🎉 Price Drop Alert!",
                    "emoji": True
                }
            },
            {
                "type": "section",
                "fields": [
                    {
                        "type": "mrkdwn",
                        "text": f"*Product:*\n{product_name}"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Savings:*\n₡{savings:,.2f} ({savings_pct:.1f}%)"
                    }
                ]
            },
            {
                "type": "section",
                "fields": [
                    {
                        "type": "mrkdwn",
                        "text": f"*Old Price:*\n₡{old_price:,.2f}"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*New Price:*\n₡{new_price:,.2f}"
                    }
                ]
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"🔗 <https://gnc.cr/product/dymatize-iso100-gourmet-chocolate-5-lb-71-servings/|View Product on GNC.cr>"
                }
            }
        ]
    }

    try:
        response = requests.post(webhook_url, json=message, timeout=10)
        response.raise_for_status()
        logger.info("Slack notification sent successfully")
    except Exception as e:
        logger.error(f"Failed to send Slack notification: {e}")


def main():
    """Main monitoring function."""
    logger.info("=" * 60)
    logger.info("GNC Price Monitor - Starting")

    try:
        # Load configuration
        config = load_config()
        product_name = config['product']['name']
        product_url = config['product']['url']
        slack_enabled = config['notifications']['slack_enabled']
        notify_on_decrease = config['notifications']['notify_on_decrease']

        logger.info(f"Monitoring: {product_name}")
        logger.info(f"URL: {product_url}")

        # Get current price
        logger.info("Fetching current price...")
        result = scrape_gnc_price(product_url)

        if not result['success']:
            logger.error(f"Scraping failed: {result['error']}")
            save_price_record(None, None, status='error', error=result['error'])
            return

        current_price = result['price']
        logger.info(f"Current price: ₡{current_price:,.2f}")

        # Get last price
        previous_price = get_last_price()
        if previous_price:
            logger.info(f"Previous price: ₡{previous_price:,.2f}")
        else:
            logger.info("No previous price found (first run)")

        # Save price record
        save_price_record(current_price, previous_price)

        # Check for price decrease
        if previous_price and current_price < previous_price:
            savings = previous_price - current_price
            savings_pct = (savings / previous_price) * 100

            logger.info(f"🎉 PRICE DROP DETECTED!")
            logger.info(f"   Savings: ₡{savings:,.2f} ({savings_pct:.1f}%)")

            # Send notification if enabled
            if slack_enabled and notify_on_decrease:
                send_slack_notification(product_name, previous_price, current_price, savings, savings_pct)
        elif previous_price and current_price > previous_price:
            increase = current_price - previous_price
            increase_pct = (increase / previous_price) * 100
            logger.info(f"Price increased by ₡{increase:,.2f} ({increase_pct:.1f}%)")
        elif previous_price and current_price == previous_price:
            logger.info("Price unchanged")

        logger.info("GNC Price Monitor - Completed successfully")

    except Exception as e:
        logger.error(f"Monitor failed with error: {e}", exc_info=True)
        save_price_record(None, None, status='error', error=str(e))

    logger.info("=" * 60)


if __name__ == '__main__':
    main()
