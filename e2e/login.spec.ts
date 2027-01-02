import { expect, test } from '@playwright/test';

import { createToken, logIn, mockBackend, MockResponses, openMenu, submitLoginForm } from './backend';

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
