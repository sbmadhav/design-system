import AxeBuilder from '@axe-core/playwright';
import { test, expect } from './fixtures';

/* The reference pages of the data-only themes: /design-system/santa/ and /design-system/vedic-math/. */

const TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];
const PAGES = [
  { id: 'santa', name: 'Call Santa', schemes: ['dark'], patterns: ['lights', 'snowfall', 'voices', 'ticket', 'beads'] },
  { id: 'vedic-math', name: 'Learn Vedic Math', schemes: ['light', 'dark'], patterns: ['sky', 'start', 'modes', 'ways', 'sutras'] },
];

for (const t of PAGES) test.describe(t.id, () => {
  const URL = `/design-system/${t.id}/`;

  test('published files are served and sources are not', async ({ request }, info) => {
    test.skip(info.project.name !== 'chromium', 'HTTP-only checks run once');
    const v = await (await request.get(`${URL}versions.json`)).json();
    for (const base of [URL, `${URL}v/${v.latest}/`])
      for (const f of v.files) expect((await request.get(base + f)).status(), base + f).toBe(200);
    for (const f of ['README.md', 'patterns.html']) expect((await request.get(URL + f)).status(), f).toBe(404);
  });

  test('loads cleanly and shows every pattern', async ({ page, issues }) => {
    await page.goto(URL);
    await expect(page.locator('h1')).toHaveText(t.name);
    for (const p of t.patterns) await expect(page.locator(`#${p} .ref-demo`)).toBeVisible();
    expect(issues.console).toEqual([]);
    expect(issues.failed).toEqual([]);
  });

  test('nothing scrolls sideways at 320px, in either direction', async ({ page }) => {
    await page.setViewportSize({ width: 320, height: 720 });
    await page.goto(URL);
    for (const dir of ['ltr', 'rtl']) {
      await page.locator(`button[value="${dir}"]`).click();
      await expect(page.locator('html')).toHaveAttribute('dir', dir);
      expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth), dir).toBeLessThanOrEqual(0);
    }
  });

  test('the motion switch and reduced motion stop everything that repeats', async ({ page }) => {
    const moving = () => page.evaluate(() => document.getAnimations().filter(a => a.effect!.getTiming().iterations === Infinity).length);
    await page.emulateMedia({ reducedMotion: 'no-preference' });
    await page.goto(URL);
    expect(await moving()).toBeGreaterThan(0);
    await page.locator('[data-set="motion"]').click();
    expect(await moving(), 'switched off').toBe(0);
    await page.emulateMedia({ reducedMotion: 'reduce' });
    await page.reload();
    expect(await moving(), 'reduced motion').toBe(0);
  });

  for (const scheme of t.schemes) test(`no WCAG 2.2 AA violations: ${scheme}`, async ({ page }) => {
    await page.emulateMedia({ colorScheme: scheme as 'light' | 'dark' });
    await page.goto(URL);
    expect(await page.evaluate(() => getComputedStyle(document.documentElement).colorScheme)).toBe(scheme);
    const r = await new AxeBuilder({ page }).withTags(TAGS).analyze();
    expect(r.violations.map(v => `${v.id}: ${v.nodes.slice(0, 4).map(n => n.target.join(' ') + ' ' + (n.any[0]?.message ?? '')).join(' | ')}`)).toEqual([]);
  });
});
