# Quick Start Guide

## 🚀 Get Started in 3 Steps

### 1. Set Up Slack Notifications

Create a Slack webhook:
1. Go to https://api.slack.com/messaging/webhooks
2. Create a new webhook for your workspace
3. Copy the webhook URL
4. Edit `.env` and paste your webhook URL:

```bash
nano .env
# Replace YOUR/WEBHOOK/URL with your actual webhook URL
```

### 2. Record Your First Price

Visit the product page and check the current price:
https://gnc.cr/product/dymatize-iso100-gourmet-chocolate-5-lb-71-servings/

Then run:

```bash
cd /home/japn65/gnc-price-monitor
source venv/bin/activate
python manual_entry.py
```

Enter the price when prompted (e.g., `48000`)

### 3. Set Up Daily Monitoring (Optional)

To get daily reminders to check the price, add a cron job:

```bash
crontab -e
```

Add this line (runs daily at 9 AM):

```
0 9 * * * cd /home/japn65/gnc-price-monitor && venv/bin/python manual_entry.py --auto >> logs/cron.log 2>&1
```

**Note:** With `--auto` flag, you'll need to manually enter the price when the script runs. For fully automated monitoring, you'll need to fix the scraper (see README.md).

## 📊 View Price History

```bash
cat data/price_history.csv
# or
column -t -s, data/price_history.csv
```

## 🔧 Troubleshooting

**Problem:** Slack notification not sent

**Solution:**
- Check your webhook URL in `.env`
- Test it manually:
```bash
curl -X POST -H 'Content-type: application/json' --data '{"text":"Test message"}' YOUR_WEBHOOK_URL
```

**Problem:** Want automated scraping

**Solution:** The GNC website uses Cloudflare protection. See README.md for options:
- Use `undetected-chromedriver`
- Use a scraping service (ScrapingBee, ScraperAPI)
- Find the API endpoint in browser DevTools

## 📈 Example Workflow

1. **Day 1:** Run `python manual_entry.py`, enter ₡48,000
2. **Day 2:** Run again, enter ₡48,000 (no change, no notification)
3. **Day 3:** Run again, enter ₡45,000
   - 🎉 **Price drop detected!**
   - Slack notification sent
   - You saved ₡3,000 (6.25%)

## 💡 Tips

- Check the price at the same time each day for consistency
- The script shows you the last recorded price before asking for the new one
- Price history is saved in CSV format - easy to analyze in Excel/Google Sheets
- You can track multiple products by creating separate config files
