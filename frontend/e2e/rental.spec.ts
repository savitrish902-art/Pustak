import { expect, test, type APIRequestContext, type Page } from '@playwright/test';

const api = 'http://127.0.0.1:8765/api/v1';
const password = 'BrowserTest123!';

async function post(request: APIRequestContext, path: string, data: object, token?: string) {
  const response = await request.post(`${api}${path}`, {
    data,
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  expect(response.ok(), `${path}: ${await response.text()}`).toBeTruthy();
  return response.json();
}

async function login(page: Page, email: string) {
  await page.goto('http://127.0.0.1:5174/');
  await page.getByRole('button', { name: 'Sign In / Register' }).click();
  await page.getByPlaceholder('you@example.com').fill(email);
  await page.getByPlaceholder('••••••••').fill(password);
  await page.getByRole('button', { name: 'Sign In', exact: true }).click();
  await expect(page.getByRole('button', { name: 'Profile' })).toBeVisible();
}

test('reader, library and courier complete a rental and return', async ({ browser, request }) => {
  const users = [
    { email: 'owner@browser.local', role: 'library_owner', full_name: 'Browser Owner' },
    { email: 'reader@browser.local', role: 'reader', full_name: 'Browser Reader' },
    { email: 'courier@browser.local', role: 'delivery_partner', full_name: 'Browser Courier' },
  ];
  for (const user of users) await post(request, '/auth/register', { ...user, password });
  const owner = (await post(request, '/auth/login', { email: users[0].email, password })).access_token;
  const admin = (await post(request, '/auth/login', { email: 'browser-admin@pustak.local', password })).access_token;
  const library = await post(request, '/libraries/', {
    name: 'Browser Test Library', address: '10 Test Street, New Delhi', latitude: 28.6139, longitude: 77.209,
  }, owner);
  const review = await request.put(`${api}/libraries/admin/${library.id}/status`, {
    headers: { Authorization: `Bearer ${admin}` },
    data: { status: 'approved', review_version: library.review_version },
  });
  expect(review.ok(), await review.text()).toBeTruthy();
  const book = await post(request, '/books/', {
    title: 'Browser Test Book', author: 'Test Author', isbn: '9780307474278', genre: 'Fiction',
  }, owner);
  await post(request, '/inventory/', {
    book_id: book.id, total_copies: 2, rental_price_per_day: 3, security_deposit: 30, condition: 'good',
  }, owner);

  const readerContext = await browser.newContext();
  const ownerContext = await browser.newContext();
  const courierContext = await browser.newContext();
  try {
    const readerPage = await readerContext.newPage();
    const ownerPage = await ownerContext.newPage();
    const courierPage = await courierContext.newPage();
    await login(readerPage, users[1].email);
    await readerPage.getByRole('button', { name: 'Save Browser Test Book to reading list' }).click();
    await readerPage.getByRole('button', { name: 'Reading List', exact: true }).click();
    await expect(readerPage.getByRole('heading', { name: 'Your reading list' })).toBeVisible();
    await expect(readerPage.getByRole('heading', { name: 'Browser Test Book' })).toBeVisible();
    await readerPage.getByRole('button', { name: 'Remove', exact: true }).click();
    await expect(readerPage.getByText('No saved books yet')).toBeVisible();
    await readerPage.getByRole('button', { name: 'Browse Books' }).first().click();
    await readerPage.getByRole('button', { name: 'Rent This Book' }).click();
    await readerPage.getByRole('button', { name: 'Select & Rent' }).click();
    await expect(readerPage.getByText('Rent Book Checkout')).toBeVisible();
    await readerPage.getByPlaceholder('Street address, apartment, locality').fill('12 Test Street, New Delhi');
    await readerPage.getByRole('button', { name: /Pay ₹/ }).click();
    await expect(readerPage.getByText('Rental Order Placed!')).toBeVisible();
    const deliveryOtp = await readerPage.getByText(/^\d{4}$/).textContent();
    await readerPage.getByRole('button', { name: 'View My Rentals' }).click();

    await login(ownerPage, users[0].email);
    await ownerPage.getByRole('button', { name: 'My Library' }).click();
    await ownerPage.getByRole('button', { name: /Rental Orders/ }).click();
    await ownerPage.getByRole('button', { name: 'Confirm & Pack Book' }).click();
    await expect(ownerPage.getByText('Status: CONFIRMED')).toBeVisible();

    await login(courierPage, users[2].email);
    await courierPage.getByRole('button', { name: 'Accept & Pick Up Order' }).click();
    await courierPage.getByPlaceholder('4-digit OTP (e.g. 1234)').fill(deliveryOtp!);
    await courierPage.getByRole('button', { name: /Verify OTP & Hand Over Book/ }).click();
    await expect(courierPage.getByText(/Doorstep OTP verified successfully/)).toBeVisible();

    await readerPage.reload();
    await readerPage.getByRole('button', { name: 'My Rentals' }).click();
    await readerPage.getByRole('button', { name: 'Request book return' }).click();
    await expect(readerPage.getByText('Return pickup OTP')).toBeVisible();
    const returnOtp = await readerPage.getByText(/^\d{4}$/).textContent();
    await courierPage.getByRole('button', { name: 'Refresh Tasks' }).click();
    await courierPage.getByRole('button', { name: 'Accept return pickup' }).click();
    await courierPage.getByPlaceholder('Reader return OTP').fill(returnOtp!);
    await courierPage.getByRole('button', { name: 'Verify return' }).click();
    await expect(courierPage.getByText(/Book received and returned to the library/)).toBeVisible();
    await ownerPage.reload();
    await ownerPage.getByRole('button', { name: 'My Library' }).click();
    await ownerPage.getByRole('button', { name: /Rental Orders/ }).click();
    await ownerPage.getByRole('button', { name: 'Inspect & record refund' }).click();
    await expect(ownerPage.getByText(/Refund recorded:/)).toBeVisible();
  } finally {
    await Promise.all([readerContext.close(), ownerContext.close(), courierContext.close()]);
  }
});
