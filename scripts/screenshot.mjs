import { chromium } from 'playwright';
import { mkdirSync } from 'fs';

mkdirSync('/workspace/kol-sentiment/shots', { recursive: true });
const browser = await chromium.launch({ headless: true });

async function shot(width, name) {
  const context = await browser.newContext({
    viewport: { width, height: 900 },
    deviceScaleFactor: 2,
  });
  const page = await context.newPage();
  page.setDefaultTimeout(20000);
  await page.goto('http://127.0.0.1:8765/', { waitUntil: 'networkidle' });
  await page.waitForSelector('#ratioCard:not([hidden]), #failCard:not([hidden])');
  await page.waitForTimeout(500);
  await page.screenshot({ path: `/workspace/kol-sentiment/shots/${name}.png`, fullPage: true });
  await context.close();
  console.log('saved', name, width);
}

await shot(390, 'phone-390');
await shot(360, 'narrow-360');
// failure state: temporarily rename latest
import { renameSync, existsSync } from 'fs';
const latest = '/workspace/kol-sentiment/data/latest.json';
const bak = '/workspace/kol-sentiment/data/latest.json.bak';
renameSync(latest, bak);
const context = await browser.newContext({ viewport: { width: 390, height: 700 }, deviceScaleFactor: 2 });
const page = await context.newPage();
await page.goto('http://127.0.0.1:8765/', { waitUntil: 'networkidle' });
await page.waitForSelector('#failCard:not([hidden])');
await page.screenshot({ path: '/workspace/kol-sentiment/shots/fail-state.png', fullPage: true });
await context.close();
renameSync(bak, latest);
console.log('saved fail-state');
await browser.close();
