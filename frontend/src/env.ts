import { defineEnvVars } from '@sveltejs/kit/env';
export const variables = defineEnvVars({
	DATABASE_URL: { description: 'Unused starter database.', optional: true }
});
