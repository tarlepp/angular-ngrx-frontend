import { expect, Locator, test } from '@playwright/test';

import { createToken, logIn, mockBackend, MockResponses, openMenu, submitLoginForm } from './backend';

/**
 * Returns the contrast ratio between the text of an element and the background
 * of the login form, as WCAG defines it: at least 4.5 is needed for normal text.
 */
const getContrast = (element: Locator): Promise<number> => element.evaluate((node: Element): number => {
  const luminance = (color: string): number => {
    const [red, green, blue] = color.match(/[\d.]+/g)!.map((value: string): number => {
      const channel = Number(value) / 255;

      return channel <= 0.03928 ? channel / 12.92 : ((channel + 0.055) / 1.055) ** 2.4;
    });

    return 0.2126 * red + 0.7152 * green + 0.0722 * blue;
  };
  const text = luminance(getComputedStyle(node).color);
  const background = luminance(getComputedStyle(node.closest('.login-container')!).backgroundColor);

  return (Math.max(text, background) + 0.05) / (Math.min(text, background) + 0.05);
});

test('allows to submit the login form only when it is valid', async ({ page }) => {
  await mockBackend(page);
  await page.goto('/auth/login');

  const username = page.locator('input[formcontrolname="username"]');
  const password = page.locator('input[formcontrolname="password"]');
  const submit = page.locator('app-login form button');

  await expect(submit).toBeDisabled();

  await username.fill('ab');
  await password.fill('password');
  await expect(submit).toBeDisabled();
  await expect(page.getByText('must contain at least three (3) characters')).toBeVisible();

  await username.fill('arnold');
  await expect(submit).toBeEnabled();
});

test('shows readable errors for the login form', async ({ page }) => {
  await mockBackend(page);
  await page.goto('/auth/login');

  await page.locator('input[formcontrolname="username"]').fill('a');
  await page.locator('input[formcontrolname="password"]').focus();
  await page.locator('input[formcontrolname="password"]').blur();

  const errors = page.locator('app-login mat-error');

  await expect(errors).toHaveCount(2);

  // Whole text needs to be above the next field
  const error = await errors.first().boundingBox();
  const nextField = await page.locator('app-login mat-form-field').last().boundingBox();

  expect(error!.y + error!.height).toBeLessThanOrEqual(nextField!.y);

  for (const element of await errors.all()) {
    expect(await getContrast(element)).toBeGreaterThanOrEqual(4.5);
  }
});

test('fits the login form on a narrow screen', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 640 });
  await mockBackend(page);
  await page.goto('/auth/login');
  await expect(page.locator('app-login form')).toBeVisible();

  const { scrollWidth, clientWidth } = await page.evaluate(() => ({
    scrollWidth: document.documentElement.scrollWidth,
    clientWidth: document.documentElement.clientWidth,
  }));

  expect(scrollWidth).toBe(clientWidth);
});

test('allows password managers to fill the login form', async ({ page }) => {
  await mockBackend(page);
  await page.goto('/auth/login');

  await expect(page.locator('input[formcontrolname="username"]')).toHaveAttribute('autocomplete', 'username');
  await expect(page.locator('input[formcontrolname="password"]')).toHaveAttribute('autocomplete', 'current-password');
  await expect(page.locator('app-login form')).not.toHaveAttribute('autocomplete', 'off');
});

test('logs the user in and keeps the session after a reload', async ({ page }) => {
  await mockBackend(page);
  await page.goto('/auth/login');

  const loginRequest = page.waitForRequest(request =>
    request.method() === 'POST' && request.url().endsWith('/v1/auth/get_token'),
  );

  await submitLoginForm(page);

  expect((await loginRequest).postDataJSON()).toEqual({ username: 'arnold', password: 'password' });
  await expect(page.getByText('You signed in.')).toBeVisible();
  await expect(page).toHaveURL('/');
  await expect(page.locator('app-header small')).toHaveText('arnold');

  // Login form isn't for users that have already logged in
  await page.goto('/auth/login');
  await expect(page).toHaveURL('/');
  await expect(page.locator('app-header small')).toHaveText('arnold');
});

test('shows an error and allows a new try when login fails', async ({ page }) => {
  const changes: MockResponses = {
    '/v1/auth/get_token': { status: 401, json: { code: 401, message: 'Invalid credentials.' } },
  };

  await mockBackend(page, changes);
  await page.goto('/auth/login');
  await submitLoginForm(page, 'wrong');

  await expect(page.getByText('Invalid credentials.')).toBeVisible();
  await expect(page).toHaveURL('/auth/login');
  await expect(page.locator('input[formcontrolname="username"]')).toHaveValue('');
  await expect(page.locator('input[formcontrolname="password"]')).toHaveValue('');
  await expect(page.locator('app-header small')).toHaveCount(0);

  changes['/v1/auth/get_token'] = { json: { token: createToken() } };
  await submitLoginForm(page);
  await expect(page.locator('app-header small')).toHaveText('arnold');
});

test('logs the user out from the user menu', async ({ page }) => {
  await mockBackend(page);
  await logIn(page);

  await openMenu(page);
  await page.getByRole('menuitem', { name: 'Logout' }).click();

  await expect(page.getByText('You signed out.')).toBeVisible();
  await expect(page.locator('app-header small')).toHaveCount(0);

  // Session needs to be removed from the browser too
  await page.goto('/profile');
  await expect(page).toHaveURL('/auth/login');
});

test('logs the user out when backend does not accept the session anymore', async ({ page }) => {
  const changes: MockResponses = {};

  await mockBackend(page, changes);
  await logIn(page);

  changes['/v1/profile'] = { status: 401, json: { code: 401, message: 'Expired JWT Token' } };
  await openMenu(page);
  await page.getByRole('menuitem', { name: 'Profile' }).click();

  await expect(page).toHaveURL('/');
  await expect(page.locator('app-header small')).toHaveCount(0);
  await page.goto('/profile');
  await expect(page).toHaveURL('/auth/login');
});
