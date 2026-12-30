# Provider boundary
Server configuration selects an ordered list of providers per task. Require explicit model IDs and credentials, validate response shape and limit request duration. Never include student records or grading keys in tutoring prompts. User-entered text can contain personal information, so warn before sending. On failure keep authored practice available. Teacher previews must precede publication.

## Teacher import routing

Set these in backend/.env and restart. Model IDs come from your own provider account. No tier or availability is assumed.

| Stage | Provider order | Credentials | Model |
| --- | --- | --- | --- |
| Page OCR | UnoRouter only | UNOROUTER_API_KEY | UNOROUTER_OCR_MODEL (required vision model accepting image_url data URLs) |
| Analysis | ANALYZE_PROVIDERS=GROQ,OPENROUTER | GROQ_API_KEY or OPENROUTER_API_KEY | GROQ_ANALYZE_MODEL or OPENROUTER_ANALYZE_MODEL |
| MCQ generation | GENERATE_PROVIDERS=OPENROUTER,GROQ | OPENROUTER_API_KEY or GROQ_API_KEY | OPENROUTER_GENERATE_MODEL or GROQ_GENERATE_MODEL |

A blank task-specific text model uses the provider's default model. To keep all requests on UnoRouter, set both text lists to UNOROUTER and set UNOROUTER_ANALYZE_MODEL and UNOROUTER_GENERATE_MODEL. To avoid cross-provider fallback use a single entry for each list. Teacher UI reports the successful provider and model. Each page is a separate call. Verify OCR against the original, particularly math and tables.

The UnoRouter chat API is documented at https://unorouter.com/en/docs/platform/quickstart. The adapter uses the OpenAI-compatible image message format. Test selected models with a non-sensitive sample before classroom use. No production data retention or cost guarantees are assumed.
