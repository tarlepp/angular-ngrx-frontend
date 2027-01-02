import { expect, Page, test } from '@playwright/test';

import { createToken, logIn, mockBackend, openMenu } from './backend';

// Uses keyboard, because submenu closes if mouse goes over another menu item on its way there
const changeToFinnish = async (page: Page): Promise<void> => {
  await openMenu(page);
  await page.getByRole('menuitem', { name: 'Language' }).press('Enter');
  await page.getByRole('menuitem', { name: 'Suomi' }).press('Enter');
};

test('changes the language and keeps it after a reload', async ({ page }) => {
  await mockBackend(page);
  await page.goto('/auth/login');
  await expect(page.locator('html')).toHaveAttribute('lang', 'en');
  await expect(page.locator('app-login h1')).toHaveText('Login');

  await changeToFinnish(page);
  await expect(page.locator('html')).toHaveAttribute('lang', 'fi');
  await expect(page.locator('app-login h1')).toHaveText('Sisäänkirjautuminen');

  await page.reload();
  await expect(page.locator('app-login h1')).toHaveText('Sisäänkirjautuminen');
  await expect(page.locator('html')).toHaveAttribute('lang', 'fi');
});

test('shows the landing page in the selected language', async ({ page }) => {
  await mockBackend(page);
  await page.goto('/');
  await expect(page.locator('app-landing')).toContainText('in desktop mode');

  await changeToFinnish(page);
  await expect(page.locator('app-landing')).toContainText('Tämä on sovelluksesi etusivu.');
  await expect(page.locator('app-landing')).toContainText('työpöytätilassa');

  await page.setViewportSize({ width: 360, height: 640 });
  await expect(page.locator('app-landing')).toContainText('mobiilitilassa');
});

test('requests data from backend with the selected language', async ({ page }) => {
  await mockBackend(page);
  await logIn(page);

  await changeToFinnish(page);
  await openMenu(page);

  const profileRequest = page.waitForRequest(request => request.url().endsWith('/v1/profile'));
  await page.getByRole('menuitem', { name: 'Profiili' }).click();

  expect((await profileRequest).headers()['accept-language']).toBe('fi');
  await expect(page.locator('app-profile h1')).toHaveText('Profiili');
});

test('uses the language of the user after login', async ({ page }) => {
  await mockBackend(page, { '/v1/auth/get_token': { json: { token: createToken('fi') } } });
  await logIn(page);

  await expect(page.locator('html')).toHaveAttribute('lang', 'fi');
  await openMenu(page);
  await expect(page.getByRole('menuitem', { name: 'Kirjaudu ulos' })).toBeVisible();
});

test('keeps the language that a logged in user has changed after a reload', async ({ page }) => {
  await mockBackend(page);
  await logIn(page);
  await changeToFinnish(page);
  await expect(page.locator('html')).toHaveAttribute('lang', 'fi');

  await page.reload();
  await expect(page.locator('app-header small')).toHaveText('arnold');
  await openMenu(page);
  await expect(page.getByRole('menuitem', { name: 'Kirjaudu ulos' })).toBeVisible();
  await expect(page.locator('html')).toHaveAttribute('lang', 'fi');

  // Language of the account is used again on the next login
  await page.getByRole('menuitem', { name: 'Kirjaudu ulos' }).click();
  await expect(page.locator('app-header small')).toHaveCount(0);
  await logIn(page);
  await expect(page.locator('html')).toHaveAttribute('lang', 'en');
});

test('uses the language of the account in a new tab', async ({ context, page }) => {
  await mockBackend(page, { '/v1/auth/get_token': { json: { token: createToken('fi') } } });
  await logIn(page);

  const newPage = await context.newPage();
  await mockBackend(newPage);
  await newPage.goto('/');

  await expect(newPage.locator('app-header small')).toHaveText('arnold');
  await expect(newPage.locator('html')).toHaveAttribute('lang', 'fi');
});
