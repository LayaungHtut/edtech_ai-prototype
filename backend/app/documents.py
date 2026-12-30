import os
import base64, io, math, threading
from typing import Annotated
import pypdfium2 as pdfium
from fastapi import HTTPException, Request
from pydantic import BaseModel, Field, StringConstraints
from .providers import generate

lock = threading.Lock()
Line = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1800)
]


class Proposal(BaseModel, extra="forbid"):
    name: Line
    objective: Line
    prerequisites: list[Line] = Field(max_length=6)
    misconceptions: list[Line] = Field(max_length=6)
    evidence: Line
    lessons: list[Line] = Field(min_length=5, max_length=5)


class Analysis(BaseModel, extra="forbid"):
    summary: Line
    concepts: list[Proposal] = Field(min_length=1, max_length=4)


class Transcript(BaseModel):
    text: str = Field(min_length=1, max_length=50000)


class SourceQuestion(Transcript):
    concept: Line
    objective: Line
    focus: str = Field(max_length=2000, default="")


async def read_pdf(request: Request):
    if request.headers.get("content-type", "").split(";")[0] != "application/pdf":
        raise HTTPException(415, "Upload a PDF.")
    limit = 4 if os.getenv("VERCEL") else 12
    raw = bytearray()
    async for part in request.stream():
        if len(raw) + len(part) > limit * 1024 * 1024:
            raise HTTPException(413, f"Choose a PDF up to {limit} MiB.")
        raw.extend(part)
    if not raw.startswith(b"%PDF-"):
        raise HTTPException(422, "Invalid PDF header.")
    return bytes(raw)


def render(raw, first, count):
    images = []
    # PDFium is not thread safe. Release the lock before network calls.
    with lock:
        try:
            with pdfium.PdfDocument(raw) as doc:
                total = len(doc)
                if first > total:
                    raise HTTPException(422, f"This PDF has only {total} pages.")
                for i in range(first - 1, min(total, first - 1 + count)):
                    page = doc[i]
                    try:
                        size = page.get_size()
                        if not all(math.isfinite(x) and 1 <= x <= 50000 for x in size):
                            raise ValueError
                        bitmap = page.render(scale=min(3, 1800 / max(size)))
                        try:
                            buf = io.BytesIO()
                            bitmap.to_pil().convert("RGB").save(buf, "JPEG", quality=90)
                            images.append(
                                (
                                    i + 1,
                                    base64.b64encode(buf.getvalue()).decode("ascii"),
                                )
                            )
                        finally:
                            bitmap.close()
                    finally:
                        page.close()
        except (
            pdfium.PdfiumError,
            ValueError,
            OSError,
            OverflowError,
            IndexError,
        ) as exc:
            raise HTTPException(
                422, "Cannot render PDF. Use an unlocked, readable copy."
            ) from exc
    return total, images


def extract(raw, first, count):
    total, images = render(raw, first, count)
    pages = []
    warning = ""
    models = []
    for number, image in images:
        content = [
            dict(type="text", text="Transcribe the page."),
            dict(
                type="image_url", image_url=dict(url="data:image/jpeg;base64," + image)
            ),
        ]
        try:
            result = generate(content, "ocr")
            models.append(result["model"])
            pages.append(dict(number=number, text=result["value"]))
        except HTTPException as exc:
            if not pages:
                raise
            warning = f"Stopped at page {number}. {exc.detail}"
            break
    return dict(
        total=total,
        pages=pages,
        model=", ".join(dict.fromkeys(models)),
        warning=warning,
    )
