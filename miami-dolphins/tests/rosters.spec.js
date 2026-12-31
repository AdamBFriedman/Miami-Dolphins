import { readFileSync } from 'node:fs';
import { expect, test } from '@playwright/test';

const data = JSON.parse(readFileSync(new URL('../src/data/rosters.json', import.meta.url), 'utf8'));
const liveUrl = '**/AdamBFriedman/Miami-Dolphins/roster-data/**';

test('season and depth filters include offensive and defensive players', async ({ page }) => {
  await page.route(liveUrl, (route) => route.abort());
  await page.goto('/');
  await page.getByLabel('Season').selectOption('2021');
  await page.getByLabel('Team', { exact: true }).selectOption('1');
  await expect(page.getByRole('button', { name: /Tua Tagovailoa/ })).toBeVisible();
  await expect(page.getByRole('button', { name: /Emmanuel Ogbah/ })).toBeVisible();
  await expect(page.getByRole('button', { name: /Jacoby Brissett/ })).toHaveCount(0);
  await expect(page.getByRole('button', { name: /Tua Tagovailoa/ }).locator('img')).toHaveAttribute('src', /tua_tagovailoa/);
  await page.getByLabel('Team', { exact: true }).selectOption('2');
  await expect(page.getByRole('button', { name: /Jacoby Brissett/ })).toBeVisible();
  await page.getByLabel('Season').selectOption('1966');
  await expect(page.getByLabel('Team', { exact: true })).toHaveValue('all');
  await expect(page.getByLabel('Team', { exact: true }).locator('option')).toHaveCount(1);
  await expect(page.getByText('Depth charts are not available for this season.')).toBeVisible();
  await expect(page.getByRole('button', { name: /Pete Jaquess/ })).toBeVisible();
});

test('newer live data updates the available seasons', async ({ page }) => {
  const updated = structuredClone(data);
  updated.generatedAt = '2099-01-01T00:00:00Z';
  updated.seasons['2098'] = {
    players: [{ id: 'test-player', name: 'Test Player', position: 'QB', number: '1' }],
    depth: null,
  };
  await page.route(liveUrl, (route) => route.fulfill({ json: updated }));
  await page.goto('/');
  await expect(page.getByLabel('Season')).toHaveValue('2098');
  await expect(page.getByRole('button', { name: /Test Player/ })).toBeVisible();
  await expect(page.getByText('Roster updates are available automatically.')).toBeAttached();
});

test('unavailable or invalid updates retain the included snapshot', async ({ page }) => {
  await page.route(liveUrl, (route) => route.fulfill({ json: { seasons: {} } }));
  await page.goto('/');
  await expect(page.getByText('Live updates are unavailable; showing the included roster snapshot.')).toBeAttached();
  await expect(page.getByLabel('Season')).toHaveValue(Object.keys(data.seasons).sort().at(-1));
  await expect(page.locator('.player-card').first()).toBeVisible();
});

test('an older live snapshot does not replace newer included data', async ({ page }) => {
  const older = structuredClone(data);
  older.generatedAt = '2000-01-01T00:00:00Z';
  delete older.seasons[Object.keys(older.seasons).sort().at(-1)];
  await page.route(liveUrl, (route) => route.fulfill({ json: older }));
  await page.goto('/');
  await expect(page.getByText('Showing the newer included roster snapshot.')).toBeVisible();
  await expect(page.getByLabel('Season')).toHaveValue(Object.keys(data.seasons).sort().at(-1));
});

test('cards fit the viewport and retain keyboard interaction', async ({ page }) => {
  await page.route(liveUrl, (route) => route.abort());
  await page.goto('/');
  const layout = await page.evaluate(() => ({
    width: document.documentElement.scrollWidth,
    viewport: document.documentElement.clientWidth,
    cards: [...document.querySelectorAll('.player-card')].map((card) => {
      const { left, right, width } = card.getBoundingClientRect();
      return { left, right, width };
    }),
  }));
  expect(layout.width).toBeLessThanOrEqual(layout.viewport);
  expect(layout.cards.length).toBeGreaterThan(0);
  for (const card of layout.cards) {
    expect(card.left).toBeGreaterThanOrEqual(0);
    expect(card.right).toBeLessThanOrEqual(layout.viewport);
    expect(card.width).toBeGreaterThan(0);
  }
  page.once('dialog', async (dialog) => {
    expect(dialog.message()).toBe('Coming soon!');
    await dialog.accept();
  });
  await page.locator('.player-card').first().focus();
  await page.keyboard.press('Enter');
});
