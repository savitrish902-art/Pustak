import { expect, test } from '@playwright/test';

test('navigation and discovery fit small and large screens', async ({ page }) => {
  for (const width of [320, 390, 768, 1024, 1440]) {
    await page.setViewportSize({ width, height: 850 });
    await page.goto('/');
    await expect(page.getByRole('heading', { name: /Books at your doorstep/ })).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);

    if (width <= 760) {
      const menu = page.getByRole('button', { name: 'Menu', exact: true });
      await expect(menu).toHaveAttribute('aria-expanded', 'false');
      await menu.click();
      await expect(page.getByRole('button', { name: 'Sign In / Register' })).toBeVisible();
      await page.getByRole('button', { name: 'Sign In / Register' }).click();
      await expect(page.getByRole('heading', { name: 'Sign In to PUSTAK' })).toBeVisible();
      await page.getByRole('button', { name: 'Close sign in' }).click();
      await expect(menu).toBeVisible();
    }
  }
});

test('reader navigation works on a narrow screen', async ({ page, request }) => {
  const response = await request.post('http://127.0.0.1:8765/api/v1/auth/register', {
    data: { email: 'mobile-reader@browser.local', password: 'BrowserTest123!', full_name: 'Mobile Reader', role: 'reader' },
  });
  expect(response.ok()).toBeTruthy();
  await page.setViewportSize({ width: 320, height: 760 });
  await page.goto('/');
  await page.getByRole('button', { name: 'Menu', exact: true }).click();
  await page.getByRole('button', { name: 'Sign In / Register' }).click();
  await page.getByPlaceholder('you@example.com').fill('mobile-reader@browser.local');
  await page.getByPlaceholder('••••••••').fill('BrowserTest123!');
  await page.getByRole('button', { name: 'Sign In', exact: true }).click();
  await page.getByRole('button', { name: 'Menu', exact: true }).click();
  await page.getByRole('button', { name: 'My Rentals' }).click();
  await expect(page.getByRole('heading', { name: 'My Book Rentals' })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(320);
  await page.getByRole('button', { name: 'Menu', exact: true }).click();
  await page.getByRole('button', { name: 'Sign Out' }).click();
  await expect(page.getByRole('heading', { name: /Books at your doorstep/ })).toBeVisible();
});

test('nearby search can recover from a server error', async ({ page }) => {
  let failing = true;
  await page.route('**/books/discover?*', route => route.fulfill({
    status: failing ? 503 : 200,
    contentType: 'application/json',
    headers: { 'Access-Control-Allow-Origin': '*' },
    body: failing ? '{"detail":"Unavailable"}' : '[]',
  }));
  await page.goto('/');
  await expect(page.getByRole('alert')).toContainText('Couldn’t load nearby books');
  failing = false;
  await page.getByRole('button', { name: 'Try again' }).click();
  await expect(page.getByText('No books found within 10 km')).toBeVisible();
});
