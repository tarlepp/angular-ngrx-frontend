import { expect, Page } from '@playwright/test';

export interface MockResponse {
  json: object;
  status?: number;
}

export type MockResponses = Record<string, MockResponse>;

const apiUrl = 'http://127.0.0.1:4311';

const encode = (value: object): string => Buffer.from(JSON.stringify(value)).toString('base64url');

// Unsigned token is enough, because frontend only reads the payload
export const createToken = (language: string = 'en'): string => [
  encode({ alg: 'none', typ: 'JWT' }),
  encode({
    exp: Math.floor(Date.now() / 1000) + 3600,
    roles: ['ROLE_USER'],
    language,
    locale: language,
    timezone: 'Europe/Helsinki',
  }),
  'signature',
].join('.');

export const profile = {
  id: '1',
  username: 'arnold',
  firstName: 'Arnold',
  lastName: 'Administrator',
  email: 'arnold@example.com',
  language: 'en',
  locale: 'en',
  timezone: 'Europe/Helsinki',
  roles: ['ROLE_USER'],
};

const responses: MockResponses = {
  '/version': { json: { version: '0.0.0' } },
  '/v1/auth/get_token': { json: { token: createToken() } },
  '/v1/profile': { json: profile },
  '/v1/profile/groups': { json: [{ id: '1', name: 'Normal users', role: { id: 'ROLE_USER' } }] },
};

/**
 * Answers to all backend requests of the page. A test can change any of the
 * responses, also later on by modifying the `changes` object that it gave.
 */
export const mockBackend = async (page: Page, changes: MockResponses = {}): Promise<void> => {
  await page.route('**/assets/config/config.dev.local.json?*', route => route.fulfill({
    json: { apiUrl, tokenUrl: `${apiUrl}/v1/auth/get_token` },
  }));
  await page.route(`${apiUrl}/**`, (route) => {
    const { pathname } = new URL(route.request().url());
    const response = changes[pathname] ?? responses[pathname];

    return response
      ? route.fulfill({ ...response, headers: { 'access-control-allow-origin': '*' } })
      : route.abort();
  });
};

export const submitLoginForm = async (page: Page, password: string = 'password'): Promise<void> => {
  await page.locator('input[formcontrolname="username"]').fill('arnold');
  await page.locator('input[formcontrolname="password"]').fill(password);
  await page.locator('app-login form button').click();
};

/**
 * Logs in and waits until the profile has been loaded, because the user menu
 * changes at that point.
 */
export const logIn = async (page: Page): Promise<void> => {
  await page.goto('/auth/login');
  await submitLoginForm(page);
  await expect(page.locator('app-header small')).toHaveText(profile.username);
};

export const openMenu = (page: Page): Promise<void> =>
  page.locator('app-header button[mat-icon-button]').click();
