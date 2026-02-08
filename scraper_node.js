#!/usr/bin/env node
/**
 * Simple Node.js scraper using puppeteer-core to fetch GNC prices
 * This can be called from Python or run standalone
 */

const url = process.argv[2] || 'https://gnc.cr/product/dymatize-iso100-gourmet-chocolate-5-lb-71-servings/';

// Try using puppeteer with system Chrome if available
const { execSync } = require('child_process');

async function scrapeWithPlaywright() {
    const { chromium } = require('playwright');

    const browser = await chromium.launch({
        headless: true,
        args: ['--no-sandbox', '--disable-setuid-sandbox']
    });

    try {
        const page = await browser.newPage();
        await page.goto(url, { waitUntil: 'networkidle', timeout: 30000 });
        await page.waitForTimeout(2000);

        const html = await page.content();
        console.log(html);
    } finally {
        await browser.close();
    }
}

scrapeWithPlaywright().catch(error => {
    console.error('Error:', error.message);
    process.exit(1);
});
