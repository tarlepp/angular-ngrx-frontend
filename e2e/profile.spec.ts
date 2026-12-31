import { expect, Page, test } from '@playwright/test';

const apiUrl = 'http://127.0.0.1:4311';

// Unsigned token is enough, because frontend only reads the payload
const encode = (value: object): string => Buffer.from(JSON.stringify(value)).toString('base64url');
const token = [
  encode({ alg: 'none', typ: 'JWT' }),
  encode({
    exp: Math.floor(Date.now() / 1000) + 3600,
    roles: ['ROLE_USER'],
    language: 'en',
    locale: 'en',
    timezone: 'Europe/Helsinki',
  }),
  'signature',
].join('.');

const responses: Record<string, object> = {
  '/version': { version: '0.0.0' },
  '/v1/auth/get_token': { token },
  '/v1/profile': {
    id: '1',
    username: 'arnold',
    firstName: 'Arnold',
    lastName: 'Administrator',
    email: 'arnold@example.com',
    language: 'en',
    locale: 'en',
    timezone: 'Europe/Helsinki',
    roles: ['ROLE_USER'],
  },
  '/v1/profile/groups': [{ id: '1', name: 'Normal users', role: { id: 'ROLE_USER' } }],
};

const mockBackend = async (page: Page, changes: Record<string, object> = {}): Promise<void> => {
  await page.route('**/assets/config/config.dev.local.json?*', route => route.fulfill({
    json: { apiUrl, tokenUrl: `${apiUrl}/v1/auth/get_token` },
  }));
  await page.route(`${apiUrl}/**`, route => {
    const { pathname } = new URL(route.request().url());
    const json = changes[pathname] ?? responses[pathname];

    return json
      ? route.fulfill({ json, headers: { 'access-control-allow-origin': '*' } })
      : route.abort();
  });
};

test('opens the profile page from the user menu', async ({ page }) => {
  const changes: Record<string, object> = {};

  await mockBackend(page, changes);
  await page.goto('/auth/login');
  await page.locator('input[formcontrolname="username"]').fill('arnold');
  await page.locator('input[formcontrolname="password"]').fill('password');
  await page.locator('form button').click();

  await expect(page.locator('app-header small')).toHaveText('arnold');

  // Data that has been changed in backend after login needs to be shown when page is opened
  changes['/v1/profile'] = { ...responses['/v1/profile'], email: 'changed@example.com' };

  await page.locator('app-header button[mat-icon-button]').click();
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
