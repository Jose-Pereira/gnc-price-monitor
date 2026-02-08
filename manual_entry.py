#!/usr/bin/env python3
"""
Manual Price Entry
Allows manual entry of GNC product prices when automated scraping is blocked.
"""

import json
import csv
import logging
import requests
import sys
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv
import os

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


def get_last_price() -> tuple:
    """
    Get the last recorded price from price history CSV.

    Returns:
        Tuple of (price, timestamp) or (None, None) if no history exists
    """
    if not PRICE_HISTORY_FILE.exists():
        return None, None

    try:
        with open(PRICE_HISTORY_FILE, 'r') as f:
            reader = csv.DictReader(f)
            rows = list(reader)
            if rows:
                # Get the most recent successful entry
                for row in reversed(rows):
                    if row['status'] == 'success' and row['price_colones']:
                        return float(row['price_colones']), row['timestamp']
        return None, None
    except Exception as e:
        logger.error(f"Error reading price history: {e}")
        return None, None


def save_price_record(price: float, previous_price: float = None, status: str = 'success', error: str = ''):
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
                    "text": "🔗 <https://gnc.cr/product/dymatize-iso100-gourmet-chocolate-5-lb-71-servings/|View Product on GNC.cr>"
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
    """Main function for manual price entry."""
    logger.info("=" * 60)
    logger.info("GNC Price Monitor - Manual Entry")

    try:
        # Load configuration
        config = load_config()
        product_name = config['product']['name']
        product_url = config['product']['url']
        slack_enabled = config['notifications']['slack_enabled']
        notify_on_decrease = config['notifications']['notify_on_decrease']

        logger.info(f"Product: {product_name}")
        logger.info(f"URL: {product_url}")
        print()

        # Get previous price
        previous_price, last_timestamp = get_last_price()
        if previous_price:
            print(f"Last recorded price: ₡{previous_price:,.2f} ({last_timestamp})")
        else:
            print("No previous price found (first entry)")
        print()

        # Get current price from user
        while True:
            try:
                price_input = input("Enter current price in colones (e.g., 45000): ").strip()
                # Remove any non-numeric characters except decimal point
                price_clean = ''.join(c for c in price_input if c.isdigit() or c == '.')
                current_price = float(price_clean)

                if current_price <= 0:
                    print("Price must be greater than 0. Please try again.")
                    continue

                # Confirm price
                print(f"\nYou entered: ₡{current_price:,.2f}")
                confirm = input("Is this correct? (y/n): ").strip().lower()

                if confirm == 'y':
                    break
                else:
                    print("Let's try again.\n")

            except ValueError:
                print("Invalid input. Please enter a number (e.g., 45000).\n")
            except KeyboardInterrupt:
                print("\n\nCancelled.")
                sys.exit(0)

        # Save price record
        save_price_record(current_price, previous_price)
        logger.info(f"Price recorded: ₡{current_price:,.2f}")

        # Check for price changes
        if previous_price:
            if current_price < previous_price:
                savings = previous_price - current_price
                savings_pct = (savings / previous_price) * 100

                print(f"\n🎉 PRICE DROP DETECTED!")
                print(f"   Savings: ₡{savings:,.2f} ({savings_pct:.1f}%)")

                # Send notification if enabled
                if slack_enabled and notify_on_decrease:
                    logger.info("Sending Slack notification...")
                    send_slack_notification(product_name, previous_price, current_price, savings, savings_pct)
                    print("   Slack notification sent!")

            elif current_price > previous_price:
                increase = current_price - previous_price
                increase_pct = (increase / previous_price) * 100
                print(f"\n⚠️  Price increased by ₡{increase:,.2f} ({increase_pct:.1f}%)")

            else:
                print(f"\n➡️  Price unchanged")

        print(f"\n✓ Price history updated")
        logger.info("Manual entry completed successfully")

    except KeyboardInterrupt:
        print("\n\nCancelled.")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Error: {e}", exc_info=True)
        sys.exit(1)

    logger.info("=" * 60)


if __name__ == '__main__':
    main()
