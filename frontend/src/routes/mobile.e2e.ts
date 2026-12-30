import { test, expect } from '@playwright/test';

for (const role of ['Student', 'Teacher']) {
	test(role + ' bottom navigation', async ({ page }) => {
		await page.setViewportSize({ width: 320, height: 640 });
		await page.goto('/');
		await page.getByRole('button', { name: role + ' demo' }).click();
		const nav = page.getByRole('navigation', { name: 'Workspace' });
		await expect(nav).toHaveCSS('position', 'fixed');
		const tabs = nav.getByRole('button');
		await expect(tabs).toHaveCount(6);
		for (const tab of await tabs.all()) {
			await expect(tab).toBeInViewport({ ratio: 1 });
			await tab.click();
			await expect(tab).toHaveAttribute('aria-current', 'page');
			await expect(page.locator('h1')).toHaveText((await tab.getAttribute('aria-label'))!);
			expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(
				true
			);
		}
		await tabs.nth(1).click();
		await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
		expect(await nav.evaluate((el) => el.getBoundingClientRect().bottom)).toBe(640);
		expect(
			await page.evaluate(
				() =>
					document.querySelector('.workspace > :last-child')!.getBoundingClientRect().bottom <=
					document.querySelector('nav')!.getBoundingClientRect().top
			)
		).toBe(true);
		await page.setViewportSize({ width: 1200, height: 800 });
		await expect(nav).toHaveCSS('position', 'static');
	});
}
