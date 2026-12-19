import AxeBuilder from '@axe-core/playwright';
import type { Page } from '@playwright/test';
import { test, expect } from './fixtures';

/* The headless core at /design-system/core/: the same markup under every theme and no theme at all. */

const URL = '/design-system/core/';
const TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];
const THEMES = ['harbor', 'kalvettu', 'santa', 'vedic-math'];
const bg = (page: Page, sel: string) => page.locator(sel).first().evaluate(el => getComputedStyle(el).backgroundColor);
const pick = async (page: Page, theme: string) => {
  await page.locator(`[data-set="theme"] button[value="${theme}"]`).click();
  await expect(page.locator('html')).toHaveAttribute('data-ds-theme', theme);
};

test('published files are served and repo-only files are not', async ({ request }, info) => {
  test.skip(info.project.name !== 'chromium', 'HTTP-only checks run once');
  const v = await (await request.get(`${URL}versions.json`)).json();
  for (const base of [URL, `${URL}v/${v.latest}/`])
    for (const f of v.files) expect((await request.get(base + f)).status(), base + f).toBe(200);
  for (const f of ['build.py', 'README.md']) expect((await request.get(URL + f)).status(), f).toBe(404);
});

test('the page loads cleanly and each theme restyles the same markup', async ({ page, issues }) => {
  await page.goto(URL);
  const seen = new Set<string>();
  for (const t of THEMES) {
    await pick(page, t);
    seen.add(await page.locator('#components').evaluate(el => ['.ds-btn--primary', '.ds-link'].map(s => getComputedStyle(el.querySelector(s)!)).map(c => c.backgroundColor + c.color).join()));
  }
  expect(seen.size, 'a button and link of its own in each theme').toBe(THEMES.length);
  expect(issues.console).toEqual([]);
  expect(issues.failed).toEqual([]);
});

test('a themed block keeps its own look whatever the page theme is', async ({ page }) => {
  await page.goto(URL);
  const look = () => page.locator('.ref-panel').evaluateAll(ps => ps.map(p => {
    const b = getComputedStyle(p.querySelector('.ds-btn--primary')!), c = getComputedStyle(p.querySelector('.ds-card')!);
    return [p.id, b.backgroundColor, b.boxShadow, b.fontFamily, c.backgroundColor, c.color, c.borderRadius].join('|');
  }));
  const before = await look();
  expect(before).toHaveLength(7);
  for (const t of THEMES) { await pick(page, t); expect(await look(), `inside ${t}`).toEqual(before); }
});

test('the scheme button uses each theme\'s own words, and hides when there is one scheme', async ({ page }) => {
  await page.emulateMedia({ colorScheme: 'light' });
  await page.goto(URL);
  const scheme = () => page.evaluate(() => getComputedStyle(document.documentElement).colorScheme);
  const button = page.locator('header [data-ds-scheme]');
  await button.click();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  await pick(page, 'kalvettu');
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'night');
  expect(await scheme()).toBe('dark');
  await button.click();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'day');
  await pick(page, 'santa');
  await expect(button).toBeHidden();
  expect(await scheme()).toBe('dark');
});

test('behaviour: toggle, choice and dialog change ARIA state and send events', async ({ page }) => {
  await page.goto(URL);
  await page.evaluate(() => { (window as any).__got = []; document.addEventListener('ds:change', e => (window as any).__got.push((e as CustomEvent).detail.value)); });
  const sw = page.locator('#components .ds-switch');
  await sw.click();
  await expect(sw).toHaveAttribute('aria-checked', 'false');
  const seg = page.locator('#components .ds-seg button');
  await seg.nth(1).click();
  await expect(seg.nth(0)).toHaveAttribute('aria-pressed', 'false');
  await expect(seg.nth(1)).toHaveAttribute('aria-pressed', 'true');
  expect(await page.evaluate(() => (window as any).__got)).toEqual([false, 'week']);
  await page.locator('[data-ds-open="hello"]').click();
  await expect(page.locator('#hello')).toBeVisible();
  await page.locator('#hello [data-ds-close]').first().click();
  await expect(page.locator('#hello')).toBeHidden();
});

test('right to left mirrors the components', async ({ page }) => {
  await page.goto(URL);
  // Gaps from the first button to the two sides of its row
  const gaps = () => page.locator('#components .ds-btn--primary').first().evaluate(el => {
    const b = el.getBoundingClientRect(), r = el.parentElement!.getBoundingClientRect();
    return { left: Math.round(b.left - r.left), right: Math.round(r.right - b.right) };
  });
  const ltr = await gaps();
  expect(ltr.left, 'starts on the left').toBeLessThan(ltr.right);
  await page.locator('button[value="rtl"]').click();
  expect((await gaps()).right, 'starts on the right').toBe(ltr.left);
  const row = page.locator('#components .ds-progress > span').first();
  const gap = await row.evaluate(el => Math.round(el.parentElement!.getBoundingClientRect().right - el.getBoundingClientRect().right));
  expect(gap, 'progress fills from the right').toBe(0);
});

test('nothing scrolls sideways at 320px in any theme', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 720 });
  await page.goto(URL);
  for (const t of THEMES) {
    await pick(page, t);
    expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth), t).toBeLessThanOrEqual(0);
  }
});

for (const t of THEMES) for (const scheme of t === 'santa' ? ['dark'] : ['light', 'dark'])
  test(`no WCAG 2.2 AA violations: ${t}, ${scheme}`, async ({ page }) => {
    await page.emulateMedia({ colorScheme: 'light' });
    await page.goto(URL);
    await pick(page, t);
    if (scheme === 'dark' && t !== 'santa') await page.locator('header [data-ds-scheme]').click();
    const r = await new AxeBuilder({ page }).withTags(TAGS).analyze();
    expect(r.violations.map(v => `${v.id}: ${v.nodes.slice(0, 4).map(n => n.target.join(' ') + ' ' + (n.any[0]?.message ?? '')).join(' | ')}`)).toEqual([]);
  });

test('the template works with any theme and with none', async ({ page, issues }) => {
  const r = await page.goto(`${URL}template.html`);
  expect(r!.status()).toBe(200);
  await expect(page.locator('h1')).toBeVisible();
  await page.evaluate(() => document.documentElement.removeAttribute('data-ds-theme'));
  const plain = await new AxeBuilder({ page }).withTags(TAGS).analyze();
  expect(plain.violations.map(v => v.id), 'unthemed').toEqual([]);
  expect(issues.failed).toEqual([]);
});
