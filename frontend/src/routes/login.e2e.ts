import { test, expect } from '@playwright/test';

test('fresh sign-up and repeat login', async ({ page }) => {
	const failures: string[] = [];
	page.on('response', (r) => {
		if (r.status() === 401) failures.push(r.url());
	});
	await page.goto('/');
	await expect(page.getByRole('button', { name: 'Teacher demo' })).toBeVisible();
	const email = 'register' + Date.now() + '@school.test';
	await page.getByText('New to Branch?', { exact: false }).click();
	await page.getByLabel('Role').selectOption('teacher');
	async function enter() {
		await page.getByLabel('Email address').fill(email);
		await page.getByLabel('Password').fill('test-password');
	}
	await enter();
	await page.getByRole('button', { name: 'Create account' }).click();
	await page.getByRole('button', { name: 'Sign out' }).click();
	await enter();
	await page.getByRole('button', { name: 'Sign in' }).click();
	await expect(page.getByRole('button', { name: 'Create classroom' })).toBeVisible();
	await page.reload();
	await expect(page.getByRole('button', { name: 'Sign out' })).toBeVisible();
	expect(failures).toEqual([]);
});
