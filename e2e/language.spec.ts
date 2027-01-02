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
