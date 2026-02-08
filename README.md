# GNC Price Monitor

Monitor prices for GNC Costa Rica products and receive Slack notifications when prices drop.

## ⚠️ Important Note About Scraping

The GNC Costa Rica website is protected by Cloudflare bot detection, which blocks automated scraping. This means the automated scraper cannot currently fetch prices directly.

**Workaround Options:**
1. **Manual Price Entry** (simplest): Use `manual_entry.py` to manually add prices
2. **Browser Automation with undetected-chromedriver** (recommended): Install additional tools to bypass detection
3. **API Monitoring**: Check if GNC has a mobile app API we can monitor

## Features

- 📊 Price history tracking in CSV
- 📱 Slack notifications for price drops
- ⏰ Daily automated checks via cron (once scraping is working)
- 📝 Manual price entry fallback

## Setup

### 1. Install Dependencies

```bash
cd /home/japn65/gnc-price-monitor
source venv/bin/activate  # or: . venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure Slack Webhook

Create a `.env` file with your Slack webhook URL:

```bash
cp .env.example .env
# Edit .env and add your webhook URL
```

Get your webhook URL from: https://api.slack.com/messaging/webhooks

### 3. Configure Product

Edit `config.json` to set the product URL and monitoring preferences.

## Usage

### Manual Price Entry (Current Method)

```bash
python manual_entry.py
# Enter the current price when prompted
```

This will:
- Record the price in price_history.csv
- Compare with previous price
- Send Slack notification if price dropped

### Automated Monitoring (Future)

Once scraping is working:

```bash
python monitor.py
```

### Automated Daily Monitoring

Add to crontab (runs daily at 9 AM):

```bash
crontab -e
```

Add this line:

```
0 9 * * * cd /home/japn65/gnc-price-monitor && venv/bin/python monitor.py >> logs/cron.log 2>&1
```

Or for manual entry:

```
0 9 * * * cd /home/japn65/gnc-price-monitor && venv/bin/python manual_entry.py --auto >> logs/cron.log 2>&1
```

## Fixing the Scraper

### Option 1: undetected-chromedriver (Recommended)

```bash
pip install undetected-chromedriver
```

Then update `scraper.py` to use undetected-chromedriver instead of requests-html.

### Option 2: Use a Scraping Service

Services like ScrapingBee, ScraperAPI, or Bright Data can bypass Cloudflare:
- https://www.scrapingbee.com/
- https://www.scraperapi.com/

### Option 3: Monitor Network Requests

Use browser DevTools to find the API endpoint that loads the price, then scrape that directly.

## Files

- `manual_entry.py` - Manual price entry script
- `scraper.py` - Automated price scraper (blocked by Cloudflare)
- `monitor.py` - Main monitoring script
- `config.json` - Product and notification settings
- `data/price_history.csv` - Historical price data
- `logs/monitor.log` - Execution logs

## Monitoring

Check logs:

```bash
tail -f logs/monitor.log
```

View price history:

```bash
cat data/price_history.csv
```

## Troubleshooting

**Cloudflare blocking:**
- Use manual_entry.py instead
- Or implement one of the solutions above

**No Slack notifications:**
- Verify webhook URL in .env file
- Test webhook manually with curl
- Check Slack app permissions

**Cron job not running:**
- Check cron logs: `tail -f logs/cron.log`
- Verify Python path: `which python3`
- Ensure file permissions: `chmod +x monitor.py`
