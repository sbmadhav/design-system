import AxeBuilder from '@axe-core/playwright';
import type { Page } from '@playwright/test';
import { test, expect } from './fixtures';

/* Kalvettu: the separate design system at /design-system/kalvettu/ (for Thirukkural for kids of all ages).
   What matters most there: it loads from its own files only, Night is asked for, right-to-left mirrors
   everything but the Tamil kural and time readouts, and Tamil is never clipped. */

const URL = '/design-system/kalvettu/';
const TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];

const left = (page: Page, selector: string) =>
  page.locator(selector).first().evaluate(el => Math.round(el.getBoundingClientRect().left));
const right = (page: Page, selector: string) =>
  page.locator(selector).first().evaluate(el => Math.round(el.getBoundingClientRect().right));

async function setDir(page: Page, dir: 'ltr' | 'rtl') {
  await page.locator(`button[data-set="dir"][value="${dir}"]`).click();
  await expect(page.locator('html')).toHaveAttribute('dir', dir);
}

test.describe('kalvettu: published files', () => {
  test.beforeEach(({}, testInfo) => test.skip(testInfo.project.name !== 'chromium', 'HTTP-only checks run once, in the chromium project'));

  test('tokens.css, components.css and tokens.json are served, for the latest version too', async ({ request }) => {
    const versions = await (await request.get(`${URL}versions.json`)).json();
    expect(versions.versions).toContain(versions.latest);
    for (const base of [URL, `${URL}v/${versions.latest}/`]) {
      for (const f of ['tokens.css', 'components.css']) {
        const r = await request.get(base + f);
        expect(r.status(), base + f).toBe(200);
        expect(r.headers()['content-type']).toMatch(/^text\/css/);
      }
      const tokens = await (await request.get(`${base}tokens.json`)).json();
      expect(tokens.version).toBe(versions.latest);
      expect(tokens.color.themes.map((t: { id: string }) => t.id)).toEqual(['day', 'night']);
    }
    const css = await (await request.get(`${URL}tokens.css`)).text();
    expect(css).toContain('[data-theme="night"]');
    expect(css).not.toContain('prefers-color-scheme');
  });

  test('every font tokens.json lists is served from this folder', async ({ request }) => {
    const tokens = await (await request.get(`${URL}tokens.json`)).json();
    expect(tokens.type.fonts.length).toBeGreaterThan(5);
    for (const f of tokens.type.fonts) {
      const r = await request.get(URL + f.file);
      expect(r.status(), f.file).toBe(200);
    }
    expect((await request.get(`${URL}motifs/kolam.svg`)).status()).toBe(200);
  });

  test('repo-only files are not published', async ({ request }) => {
    for (const f of ['build.py', 'README.md']) {
      expect((await request.get(URL + f)).status(), f).toBe(404);
    }
  });
});

test.describe('kalvettu: reference page', () => {
  test('loads cleanly, from its own files only', async ({ page, issues }) => {
    const elsewhere: string[] = [];
    page.on('request', r => {
      const u = r.url();
      if (!u.startsWith('data:') && !new globalThis.URL(u).pathname.startsWith(URL)) elsewhere.push(u);
    });
    await page.goto(URL);
    await page.waitForLoadState('networkidle');
    await expect(page.locator('h1')).toHaveText('Kalvettu');
    await page.evaluate(() => document.fonts.ready);
    const fonts = await page.evaluate(() => [...document.fonts].filter(f => f.status === 'loaded').map(f => f.family.replace(/["']/g, '')));
    expect(fonts).toEqual(expect.arrayContaining(['Castoro', 'Tiro Tamil', 'Noto Sans']));
    expect(elsewhere, 'requests outside /design-system/kalvettu/').toEqual([]);
    expect(issues.console).toEqual([]);
    expect(issues.failed).toEqual([]);
  });

  test('is a separate system: no Madhav header, kid mode or tokens', async ({ page }) => {
    await page.goto(URL);
    await expect(page.locator('.site-header, #exploreBtn, #themeBtn')).toHaveCount(0);
    await expect(page.locator('.pro, .kid')).toHaveCount(0);
    const coral = await page.evaluate(() => getComputedStyle(document.documentElement).getPropertyValue('--coral').trim());
    expect(coral).toBe('');
    await expect(page.locator('a[href="/design-system/"]')).toBeVisible();
  });

  test('Day is the default and Night is asked for, whatever the system setting', async ({ page }) => {
    await page.emulateMedia({ colorScheme: 'dark' });
    await page.goto(URL);
    const olai = () => page.evaluate(() => getComputedStyle(document.documentElement).getPropertyValue('--olai').trim());
    const day = await olai();
    await expect(page.locator('html')).toHaveAttribute('data-theme', 'day');
    await page.locator('button[data-set="theme"][value="night"]').click();
    await expect(page.locator('html')).toHaveAttribute('data-theme', 'night');
    await expect(page.locator('button[data-set="theme"][value="night"]')).toHaveAttribute('aria-pressed', 'true');
    expect(await olai()).not.toBe(day);
  });

  test('right to left mirrors the bar, garland, buttons and player', async ({ page }) => {
    await page.goto(URL);
    const width = page.viewportSize()!.width;
    const before = {
      brand: await left(page, '.kv-bar__brand'),
      bead: await left(page, '#kit-garland .kv-bead'),
      play: await left(page, '#kit-player .kv-play'),
      time: await left(page, '#kit-player .kv-time'),
      track: await left(page, '#kit-player .kv-parts'),
    };
    // Left to right: brand at the start edge; play comes before the track.
    expect(before.brand).toBeLessThan(width / 2);
    expect(before.play).toBeLessThan(before.track);

    await setDir(page, 'rtl');
    expect(await right(page, '.kv-bar__brand')).toBeGreaterThan(width / 2);
    expect(await left(page, '#kit-garland .kv-bead')).toBeGreaterThan(before.bead);
    // The audio player mirrors too: play sits at the right of its track, and the first part is the rightmost.
    expect(await left(page, '#kit-player .kv-play')).toBeGreaterThan(await left(page, '#kit-player .kv-parts'));
    const parts = await page.locator('#kit-player .kv-part').evaluateAll(els => els.map(el => el.getBoundingClientRect().left));
    expect(parts[0]).toBeGreaterThan(parts[parts.length - 1]);
    // An icon that points flips.
    const flip = await page.locator('#kit-button .kv-points').first().evaluate(el => getComputedStyle(el).transform);
    expect(flip).toContain('matrix(-1');

    await setDir(page, 'ltr');
    expect(await left(page, '#kit-player .kv-play')).toBe(before.play);
  });

  test('the Tamil kural and time readouts stay left to right in a right-to-left page', async ({ page }) => {
    await page.goto(URL);
    const words = () => page.locator('#kit-words .kv-leaf').first().locator('.kv-word').evaluateAll(els => els.map(el => Math.round(el.getBoundingClientRect().left)));
    const ltr = await words();
    await setDir(page, 'rtl');
    const rtl = await words();
    // Same reading order: the first word of the line is still the leftmost.
    expect(rtl[0]).toBe(Math.min(...rtl));
    expect(rtl.map((x, i) => x - rtl[0])).toEqual(ltr.map((x, i) => x - ltr[0]));
    for (const sel of ['#kit-words .kv-leaf', '#kit-slab .kv-verse', '#kit-player .kv-time']) {
      expect(await page.locator(sel).first().evaluate(el => getComputedStyle(el).direction), sel).toBe('ltr');
    }
    expect(await page.locator('#kit-player .kv-player').evaluate(el => getComputedStyle(el).direction)).toBe('rtl');
  });

  for (const dir of ['ltr', 'rtl'] as const) {
    for (const width of [320, 390]) {
      test(`nothing overflows at ${width}px (${dir})`, async ({ page }) => {
        await page.setViewportSize({ width, height: 800 });
        await page.goto(URL);
        if (dir === 'rtl') await setDir(page, 'rtl');
        await page.evaluate(() => document.fonts.ready);
        const doc = await page.evaluate(() => document.documentElement.scrollWidth);
        expect(doc, 'the page scrolls sideways').toBeLessThanOrEqual(width);
        // Tamil is never clipped: every word, verse and control holds its own text.
        const clipped = await page.locator('.kv-word, .kv-word__ta, .kv-verse, .kv-btn, .kv-part, .kv-leaf, .kv-slab').evaluateAll(els =>
          els.filter(el => el.scrollWidth > el.clientWidth + 1).map(el => `${el.className}: ${el.scrollWidth} > ${el.clientWidth}`));
        expect(clipped).toEqual([]);
        const outside = await page.locator('#kit .kv-word, #kit .kv-btn, #kit .kv-bead, #kit .kv-play').evaluateAll((els, w) =>
          els.filter(el => { const r = el.getBoundingClientRect(); return r.left < -1 || r.right > w + 1; }).map(el => el.className), width);
        expect(outside).toEqual([]);
      });
    }
  }

  test('on a phone the garland is two rows of five', async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 800 });
    await page.goto(URL);
    const tops = await page.locator('#kit-garland .kv-bead').evaluateAll(els => els.map(el => Math.round(el.getBoundingClientRect().top)));
    expect(tops).toHaveLength(10);
    expect(new Set(tops.slice(0, 5)).size).toBe(1);
    expect(new Set(tops.slice(5)).size).toBe(1);
    expect(tops[5]).toBeGreaterThan(tops[0]);
  });

  test('a word tile is a button: tapping selects it and only it', async ({ page }) => {
    await page.goto(URL);
    const tiles = page.locator('#kit-words .kv-word');
    await tiles.nth(3).click();
    await expect(tiles.nth(3)).toHaveAttribute('aria-pressed', 'true');
    await expect(page.locator('#kit-words .kv-word[aria-pressed="true"]')).toHaveCount(1);
    await tiles.nth(0).focus();
    await page.keyboard.press('Enter');
    await expect(tiles.nth(0)).toHaveAttribute('aria-pressed', 'true');
  });

  test('targets are at least 44px', async ({ page }) => {
    await page.goto(URL);
    const small = await page.locator('#kit .kv-btn, #kit .kv-bead, #kit .kv-word, #kit .kv-play, #kit .kv-part, .kv-switch button').evaluateAll(els =>
      els.filter(el => { const r = el.getBoundingClientRect(); return r.height < 44 || r.width < 44; }).map(el => `${el.className} ${Math.round(el.getBoundingClientRect().width)}x${Math.round(el.getBoundingClientRect().height)}`));
    expect(small).toEqual([]);
  });

  test('moving decoration stops for reduced motion', async ({ page }) => {
    await page.emulateMedia({ reducedMotion: 'reduce' });
    await page.goto(URL);
    const moving = await page.locator('.kv-float, .kv-drip, .kv-sketch path, .kv-parallax').evaluateAll(els =>
      els.filter(el => getComputedStyle(el).animationName !== 'none').map(el => String((el as HTMLElement).className || el.tagName)));
    expect(moving).toEqual([]);
  });
});

test.describe('kalvettu: accessibility', () => {
  test.beforeEach(({}, testInfo) => test.skip(testInfo.project.name !== 'chromium', 'axe runs once, in the chromium project'));

  for (const theme of ['day', 'night'] as const) {
    for (const dir of ['ltr', 'rtl'] as const) {
      test(`no serious or critical axe violations (${theme}, ${dir})`, async ({ page }) => {
        await page.goto(URL);
        await page.waitForLoadState('networkidle');
        await page.locator(`button[data-set="theme"][value="${theme}"]`).click();
        await setDir(page, dir);
        const r = await new AxeBuilder({ page }).withTags(TAGS).analyze();
        const found = r.violations
          .filter(v => v.impact === 'serious' || v.impact === 'critical')
          .flatMap(v => v.nodes.map(n => ({ rule: v.id, target: n.target.join(' '), summary: n.failureSummary })));
        expect(found, JSON.stringify(found, null, 2)).toEqual([]);
      });
    }
  }
});
