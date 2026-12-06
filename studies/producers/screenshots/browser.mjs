// usage: node browser.mjs <url> <out-prefix> [viewport height]  -> <out-prefix>.png, <out-prefix>.txt
// Headless Chrome for Testing with its own profile: select all and copy inside the viewer,
// screenshot, then read the browser's clipboard from a page on the same origin.
// PUPPETEER: path to the puppeteer package entry (default: resolve "puppeteer").
import { writeFileSync } from 'node:fs';

const [url, out, height = '360'] = process.argv.slice(2);
if (!url || !out) throw new Error('usage: node browser.mjs <url> <out-prefix>');
const { default: puppeteer } = await import(process.env.PUPPETEER ?? 'puppeteer');
const origin = new URL(url).origin;
const wait = ms => new Promise(r => setTimeout(r, ms));

const browser = await puppeteer.launch({ headless: true, defaultViewport: { width: 700, height: Number(height), deviceScaleFactor: 2 } });
try {
  // write: pdf.js's own copy handler sets the clipboard text, and without it nothing is copied
  await browser.defaultBrowserContext().overridePermissions(origin, ['clipboard-read', 'clipboard-sanitized-write']);
  const page = await browser.newPage();
  await page.goto(url, { waitUntil: 'networkidle0' });
  const reader = await browser.newPage();
  await reader.goto(origin + '/');
  let text = '';
  for (let tries = 0; !text && tries < 5; tries++) {  // the viewers lay out the text layer after load
    await page.bringToFront();
    await wait(1500);
    await page.mouse.click(450, 200);
    await page.keyboard.press('KeyA', { commands: ['SelectAll'] });
    await page.keyboard.press('KeyC', { commands: ['Copy'] });
    await wait(500);
    await reader.bringToFront();
    text = await reader.evaluate(() => navigator.clipboard.readText());
  }
  if (!text) throw new Error(`${url}: nothing was copied`);
  await page.bringToFront();
  await page.screenshot({ path: `${out}.png` });
  writeFileSync(`${out}.txt`, text);
  console.log(`${out}: ${Buffer.byteLength(text)} bytes copied`);
} finally {
  await browser.close();
}
