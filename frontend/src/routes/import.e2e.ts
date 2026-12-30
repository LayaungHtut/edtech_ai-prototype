import { test, expect } from '@playwright/test';
test('teacher reviews OCR and drafts before publication', async ({ page }) => {
	await page.route('**/imports/ocr?*', (route) =>
		route.fulfill({
			json: { pages: [{ number: 1, text: 'x2' }], total: 1, model: 'vision', warning: '' }
		})
	);
	await page.route('**/imports/analyze', (route) => {
		expect(route.request().postDataJSON().text).toBe('x²');
		return route.fulfill({
			json: {
				provider: 'GROQ',
				model: 'analysis',
				value: {
					summary: 'Exponents',
					concepts: [
						{
							name: 'Squares',
							objective: 'Work with powers',
							evidence: 'x²',
							prerequisites: ['Multiplication'],
							misconceptions: ['Doubling'],
							lessons: ['Draw a square', 'Floor tiles', 'Multiply', 'Proof', 'Example']
						}
					]
				}
			}
		});
	});
	await page.route('**/imports/question', (route) =>
		route.fulfill({
			json: {
				provider: 'OPENROUTER',
				model: 'writer',
				value: {
					prompt: 'What is 5 squared?',
					answer: 2,
					options: ['10', '5', '25', '15'],
					reasons: ['Doubled', 'Unchanged', '', 'Tripled'],
					hints: ['Think area', '5 × 5', '25']
				}
			}
		})
	);
	await page.goto('/');
	await page.getByRole('button', { name: 'Teacher demo' }).click();
	await page.getByRole('button', { name: 'Class studio' }).click();
	await page.getByText('Import from PDF').click();
	await page
		.locator('input[accept*="pdf"]')
		.setInputFiles({
			name: 'sample.pdf',
			mimeType: 'application/pdf',
			buffer: Buffer.from('%PDF-')
		});
	await page.getByText('Read with UnoRouter').click();
	const text = page.getByPlaceholder('Read pages above', { exact: false });
	await expect(text).toHaveValue('[Page 1]\nx2');
	await text.fill('x²');
	await page.getByText('Analyze material').click();
	await page.getByText('Review five teaching modes', { exact: false }).click();
	await expect(page.getByLabel('Concept name')).toHaveValue('Squares');
	await expect(page.getByLabel('Visual', { exact: true })).toHaveValue('Draw a square');
	await page.getByText('Generate question for review').click();
	await expect(page.getByLabel('Question', { exact: true })).toHaveValue('What is 5 squared?');
	const before = await (await page.request.get('/api/state')).json();
	expect(before.bank.some((q: { prompt: string }) => q.prompt === 'What is 5 squared?')).toBe(
		false
	);
	await page.getByLabel('Question family').fill('square-import');
	await page.getByRole('button', { name: 'Approve and publish' }).click();
	await expect(page.getByText('Saved.', { exact: true })).toBeVisible();
	const after = await (await page.request.get('/api/state')).json();
	expect(after.bank.length).toBe(before.bank.length + 1);
});
