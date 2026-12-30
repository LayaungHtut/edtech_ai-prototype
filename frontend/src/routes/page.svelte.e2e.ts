import { test, expect } from '@playwright/test';
test('prerequisite recovery persists across roles', async ({ page }) => {
	page.on('pageerror', (e) => console.log(e.message));
	const headers = { 'X-Branch': '1' };
	const email = 'learner' + Date.now() + '@branch.test';
	const login = await page.request.post('/api/login', {
		headers,
		data: { role: 'student', email, password: 'testing123' }
	});
	expect(login.ok()).toBeTruthy();
	const join = await page.request.post('/api/classroom', { headers, data: { name: 'sample2026' } });
	expect(join.ok()).toBeTruthy();
	await page.goto('/');
	const click = async (name: string) =>
		page.getByRole('button', { name }).first().click({ timeout: 12000 });

	await click('Start evaluation');
	await click('(x+2)(x+6)');
	await click('Submit answer');
	await click('Review Factorization');
	await click('Guided practice');
	await click('Minimum hint');
	await expect(page.getByText('Look for two factors of 20.')).toBeVisible();
	await click('Partial solution');
	await expect(page.getByText('Compare the sums', { exact: false })).toBeVisible();
	await click('(x+4)(x+5)');
	await click('Submit answer');
	await click('Practice Factorization');
	await click('Unseen quiz');
	await click('Start unseen');
	await click('x + 5');
	await click('Submit answer');
	await click('Back to overview');
	await click('Sign out');
	await page.setViewportSize({ width: 390, height: 844 });
	await click('Teacher demo');
	await page.getByLabel('Selected student').selectOption({ label: email });
	await expect(page.getByText('A rectangle has area', { exact: false })).toBeVisible();
	await click('Class mistakes');
	await expect(page.getByText(/affected/)).toBeVisible();
	expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
});
