import { expect, test } from '@playwright/test';

test('navigates from the landing page to the login form', async ({ page }) => {
  const unexpectedApiRequests: Array<string> = [];
  const externalRequests: Array<string> = [];

  page.on('request', (request) => {
    const url = new URL(request.url());
    if (url.protocol.startsWith('http') && url.hostname !== '127.0.0.1') {
      externalRequests.push(request.url());
    }
  });

  await page.route('**/assets/config/config.dev.local.json?*', route => route.fulfill({
    json: {
      apiUrl: 'http://127.0.0.1:4311',
      tokenUrl: 'http://127.0.0.1:4311/v1/auth/get_token',
    },
  }));
  await page.route('http://127.0.0.1:4311/**', (route) => {
    const url = new URL(route.request().url());
    if (url.pathname === '/version') {
      return route.fulfill({
        json: { version: '0.0.0' },
        headers: { 'access-control-allow-origin': '*' },
      });
    }

    unexpectedApiRequests.push(url.pathname);
    return route.abort();
  });

  const backendVersion = page.waitForResponse(response =>
    response.url().startsWith('http://127.0.0.1:4311/version?'),
  );
  await page.goto('/');
  expect((await backendVersion).ok()).toBe(true);
  await expect(page.getByText('This is the landing page of your application.')).toBeVisible();
  await expect(page.locator('.app-loading')).toHaveCount(0);
  await page.locator('app-header button[mat-icon-button]').click();
  await expect.poll(() => page.evaluate(() => [...document.fonts]
    .filter(font => font.status === 'loaded')
    .map(font => font.family.replaceAll('"', '')),
  )).toEqual(expect.arrayContaining(['Roboto', 'Material Icons']));
  await page.getByRole('menuitem', { name: /login/i }).click();

  await expect(page).toHaveURL(/\/auth\/login$/);
  await expect(page.locator('input[formcontrolname="username"]')).toBeVisible();
  await expect(page.locator('input[formcontrolname="password"]')).toBeVisible();
  await expect(page.locator('form button[type="submit"], form button:not([type])')).toBeDisabled();
  expect(unexpectedApiRequests).toEqual([]);
  expect(externalRequests).toEqual([]);
});
