import { test, expect } from '@playwright/test';
test('student profile and password persist across sessions', async ({ page }) => {
	const email = 'profile' + Date.now() + '@example.test';
	const signup = await page.request.post('/api/login', {
		headers: { 'X-Branch': '1' },
		data: { role: 'student', email, password: 'first-pass' }
	});
	expect(signup.ok()).toBeTruthy();
	await page.setViewportSize({ width: 320, height: 640 });
	await page.goto('/');
	const open = () => page.getByRole('button', { name: 'Profile settings' }).click();
	await open();
	const dialog = page.getByRole('dialog');
	await dialog.getByLabel('Display name').fill('Aye Min');
	await dialog.getByRole('button', { name: 'Teal' }).click();
	await dialog.getByText('Save profile').click();
	await expect(dialog.getByRole('status')).toHaveText('Profile saved.');
	expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
	await page.reload();
	await open();
	await expect(dialog.getByLabel('Display name')).toHaveValue('Aye Min');
	await expect(dialog.getByRole('button', { name: 'Teal' })).toHaveAttribute(
		'aria-pressed',
		'true'
	);
	await dialog.getByRole('button', { name: 'Password' }).click();
	await dialog.getByLabel('Current password').fill('first-pass');
	await dialog.getByLabel('New password', { exact: true }).fill('second-pass');
	await dialog.getByLabel('Confirm new password').fill('second-pass');
	await dialog.getByRole('button', { name: 'Change password' }).click();
	await expect(dialog.getByRole('status')).toContainText('Password updated');
	await page.keyboard.press('Escape');
	await page.getByRole('button', { name: 'Sign out' }).click();
	await page.getByLabel('Email address').fill(email);
	await page.getByLabel('Password').fill('second-pass');
	await page.getByRole('button', { name: 'Sign in' }).click();
	await page.setViewportSize({ width: 1200, height: 800 });
	await expect(page.getByText('Aye Min', { exact: true })).toBeVisible();
});
