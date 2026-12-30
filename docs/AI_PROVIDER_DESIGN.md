# OpenRouter integration

All five AI tasks use https://openrouter.ai/api/v1/chat/completions with the backend OPENROUTER_API_KEY. The default OPENROUTER_MODEL is openrouter/free. Blank overrides inherit that default. Old provider lists and custom base URLs are ignored.

| Task | Optional model ID | Required capability |
| --- | --- | --- |
| Transcribe selected PDF pages | OPENROUTER_OCR_MODEL | Image input |
| Analyze lessons | OPENROUTER_ANALYZE_MODEL | JSON Schema |
| Draft questions | OPENROUTER_GENERATE_MODEL | JSON Schema |
| Tutor | OPENROUTER_TUTOR_MODEL | Text |
| Derivation feedback | OPENROUTER_DERIVE_MODEL | Text |

The free router selects an available compatible model per request. Availability, privacy settings and rate limits vary. Explicit model IDs may incur charges. No second API is used if OpenRouter fails. See https://openrouter.ai/openrouter/free for the routing policy.

Only selected page images are sent for OCR, one per request. Teachers verify the transcript before analysis. Analysis and question drafts are validated in Python and stay unpublished until reviewed. Tutoring sends the topic and learner text. Keep personal data out of prompts and uploaded pages. Grading and review scheduling run independently in Python.
