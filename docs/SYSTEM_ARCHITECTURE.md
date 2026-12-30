# Modular monolith
Browser → SvelteKit /api proxy → FastAPI → SQLAlchemy → Neon. One transaction per mutation. Optional outbound AI and Cloudinary requests stay on the server.
- frontend/src/routes holds the workspace and role navigation. frontend/src/lib holds reusable learning views.
- backend/app holds persistence, API, evidence rules, sample curriculum and providers. backend/migrations tracks schema. backend/tests and frontend/e2e exercise the loop.
- docs holds contracts and release gates.

Risks include leaked solutions, duplicate submissions, sparse question pools, guessed diagnoses, cross-class reads, AI outages and inaccurate retention estimates. Scope queries by membership, lock attempts, reveal hints individually, reserve question families on exposure, show uncertainty and stop when the pool runs dry. Require teacher review for generated items. Keep demo identities local.
