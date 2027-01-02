import { expect, test } from '@playwright/test';

import { logIn, mockBackend, MockResponses, openMenu, profile } from './backend';

test('opens the profile page from the user menu', async ({ page }) => {
  const changes: MockResponses = {};

  await mockBackend(page, changes);
  await logIn(page);

  // Data that has been changed in backend after login needs to be shown when page is opened
  changes['/v1/profile'] = { json: { ...profile, email: 'changed@example.com' } };

  await openMenu(page);
  await page.getByRole('menuitem', { name: /profile/i }).click();

  await expect(page).toHaveURL(/\/profile$/);
  await expect(page.locator('app-profile')).toContainText('Arnold Administrator');
  await expect(page.locator('app-profile')).toContainText('changed@example.com');
  await expect(page.locator('app-profile')).toContainText('Normal users');

  // Content needs to fit also to a small screen
  await page.setViewportSize({ width: 360, height: 640 });
  const box = await page.locator('.profile-container').boundingBox();
  expect(box?.x).toBeGreaterThanOrEqual(0);
  expect((box?.x ?? 0) + (box?.width ?? Infinity)).toBeLessThanOrEqual(360);

  // Profile page needs to work also when user reloads it
  await page.reload();
  await expect(page).toHaveURL(/\/profile$/);
  await expect(page.locator('app-profile')).toContainText('Arnold Administrator');
});

test('redirects an anonymous user from the profile page to the login form', async ({ page }) => {
  await mockBackend(page);
  await page.goto('/profile');

  await expect(page).toHaveURL(/\/auth\/login$/);
  await expect(page.locator('input[formcontrolname="username"]')).toBeVisible();
});

test('shows the profile also when user groups are not available', async ({ page }) => {
  await mockBackend(page, { '/v1/profile/groups': { status: 500, json: { message: 'Groups failed' } } });
  await logIn(page);
  await openMenu(page);
  await page.getByRole('menuitem', { name: 'Profile' }).click();

  await expect(page.locator('app-profile')).toContainText('Arnold Administrator');
  await expect(page.locator('app-profile')).toContainText('Not available right now.');
});
