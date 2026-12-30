"""Build a source-only ZIP for the Branch classroom pilot."""

from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

root = Path(__file__).resolve().parents[1]
files = set()
patterns = [
    "README.md",
    "package.json",
    "scripts/dev.mjs",
    "VERCEL.md",
    "AGENTS.md",
    ".python-version",
    ".gitignore",
    ".vercelignore",
    "vercel.json",
    "requirements.txt",
    "backend/main.py",
    "backend/.python-version",
    "backend/app/*.py",
    "backend/migrations/**/*.py",
    "backend/alembic.ini",
    "backend/requirements.txt",
    "backend/tests/*.py",
    "frontend/package*.json",
    "frontend/src/**/*.ts",
    "frontend/src/**/*.svelte",
    "frontend/src/**/*.html",
    "frontend/src/**/*.svg",
    "frontend/src/**/*.css",
    "frontend/static/robots.txt",
    "frontend/vite.config.ts",
    "frontend/tsconfig.json",
    "frontend/playwright.config.ts",
    "frontend/.npmrc",
    "frontend/.gitignore",
    "frontend/AGENTS.md",
    "scripts/check_vercel.py",
    "scripts/package_pilot.py",
    "docs/*.md",
    "start-local.ps1",
]
for pattern in patterns:
    files.update(p for p in root.glob(pattern) if p.is_file() and not p.is_symlink())
archive = root / "Branch-Vercel.zip"
with ZipFile(archive, "w", ZIP_DEFLATED) as out:
    for file in sorted(files):
        name = file.relative_to(root).as_posix()
        assert ".env" not in name and not name.endswith((".db", ".log"))
        out.write(file, name)
with ZipFile(archive) as check:
    assert not check.testzip()
    assert {
        "backend/main.py",
        "frontend/src/routes/+page.ts",
        "backend/app/main.py",
        "vercel.json",
    } <= set(check.namelist())
    print(f"{len(check.namelist())} source files verified in {archive.name}")
