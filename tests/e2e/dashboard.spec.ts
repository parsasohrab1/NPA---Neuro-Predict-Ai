import { test, expect } from '@playwright/test';

test('research dashboard filters and switches datasets locally', async ({ page }) => {
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.goto('/');
  await expect(page.locator('html')).toHaveAttribute('dir', 'rtl');
  await expect(page.locator('.metric')).toHaveCount(4);
  await page.locator('#cohort-source').selectOption('base');
  await expect(page.locator('#cohort-source')).toHaveValue('base');
  await page.locator('#reset-cohort').click();
  await page.locator('nav button[data-view="quality"]').first().click();
  await expect(page.locator('.quality-row')).toHaveCount(5);
  await page.locator('nav button[data-view="voice"]').first().click();
  await expect(page.locator('.voice-table tbody tr')).toHaveCount(15);
  expect(errors).toEqual([]);
});
