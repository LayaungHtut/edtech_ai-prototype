import { defineConfig } from '@playwright/test';
export default defineConfig({
	webServer: process.env.RUNNING_SERVERS
		? []
		: [
				{ command: 'python -m app.browser_test', cwd: '../backend', port: 8112, timeout: 120000 },
				{
					command: 'npm run dev -- --host 127.0.0.1 --port 5188 --strictPort',
					env: { API_TARGET: 'http://127.0.0.1:8112' },
					port: 5188,
					timeout: 120000
				}
			],
	use: {
		launchOptions: { executablePath: process.env.CHROMIUM_PATH },
		baseURL: 'http://127.0.0.1:5188'
	},
	timeout: 60000,
	testMatch: '**/*.e2e.ts'
});
