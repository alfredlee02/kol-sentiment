import { chromium } from 'playwright-core';
import { renameSync } from 'fs';
const browser = await chromium.launch({ executablePath: '/usr/bin/google-chrome', headless: true, args: ['--no-sandbox','--disable-gpu'] });
const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2 });
const page = await ctx.newPage();
page.on('pageerror', e => console.log('PAGEERROR', e.message));
await page.goto('http://127.0.0.1:8899/?r=' + Date.now(), { waitUntil: 'networkidle' });
await page.waitForSelector('#ratioCard:not([hidden])');
await page.screenshot({ path: 'shots/v2-top-390.png' });
console.log('title', await page.locator('h1').innerText(), await page.locator('.ver').innerText());
console.log('cov', await page.locator('#covSummary').innerText());
console.log('windows', (await page.locator('#windows').innerText()).replace(/\n/g, ' | '));
await page.locator('#newsPanews').scrollIntoViewIfNeeded();
await page.waitForTimeout(300);
await page.screenshot({ path: 'shots/v2-news-390.png' });
console.log('pn', (await page.locator('#newsPanews').innerText()).slice(0, 500).replace(/\n/g, ' | '));
await ctx.close();
const latest = 'data/latest.json', bak = 'data/latest.json.bak';
renameSync(latest, bak);
try {
  const c2 = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2 });
  const p2 = await c2.newPage();
  await p2.goto('http://127.0.0.1:8899/?r=' + Date.now(), { waitUntil: 'networkidle' });
  await p2.waitForSelector('#failCard:not([hidden])');
  await p2.screenshot({ path: 'shots/v2-fail-390.png' });
  console.log('fail', await p2.locator('#failMsg').innerText());
} finally { renameSync(bak, latest); }
await browser.close();
