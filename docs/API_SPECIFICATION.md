# HTTP contract
Same-origin JSON under /api. Account registration and login issue a cookie. GET state returns authorized classes, current curriculum and role-specific evidence. Teacher writes include classroom, concept and question creation. Student writes include join, start, hint and submit. Start returns options and a deadline without the key. Submit grades once on the server. A completed attempt exposes its explanation. Invalid membership or role fails closed. FastAPI /docs supplies exact payloads.

## PDF import
Teacher-only POST requests require the session cookie and X-Branch header set to 1. No import endpoint publishes anything.

- /api/{room}/imports/ocr?first=1&count=1 accepts application/pdf bytes. Returns total page count, model, numbered pages and a warning for partial results.
- /api/{room}/imports/analyze accepts text up to 50,000 characters. Returns a summary and up to four proposed concepts with evidence, objectives, five teaching modes, misconceptions and prerequisite suggestions.
- /api/{room}/imports/question accepts text, concept, objective and optional focus. Returns one draft with four options, reasons, key and three hints.
- Both text stages wrap the draft in provider, model and value. Only the existing concept and question endpoints save reviewed content.
