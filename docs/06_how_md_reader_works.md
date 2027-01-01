# 6. How `md-reader` Works Under the Hood

> **Goal:** Understand how the pieces of `md-reader` fit together so you can safely customize or extend the engine.

## Repository Layout

```text
md-reader/
├── .github/workflows/
│   └── deploy-book.yml       # Reusable GitHub Actions workflow called by book repos
├── docs/                     # This user guide (also previewable via md-reader itself)
├── mkdocs.base.yml           # Shared Material theme, palette, features & extensions
├── reader/
│   ├── css/
│   │   ├── reader-screen.css # Screen reading UI & --reader-* CSS variables
│   │   ├── print-a4.css      # A4 print & Obsidian PDF stylesheet
│   │   └── print-legal.css   # US Legal print & Obsidian PDF stylesheet
│   └── js/
│       └── reader.js         # Header controls, progress bar, TOC drawer & table cues
├── scripts/
│   └── prepare_site.py       # Content discovery, staging, link normalization & auto-nav
└── templates/
    └── new-book/             # Minimal starter files for new book repositories
```

## Build & Deploy Pipeline

When a book repository pushes to `main`, `.github/workflows/deploy-book.yml` runs these steps:

1. **Check out both repositories:** Book repo into `.` and `md-reader` into `_reader_repo/`.
2. **Install dependencies:** Installs `mkdocs-material` (plus any `extra_packages` input).
3. **Stage workspace via `scripts/prepare_site.py`:**
   * `find_source_dir()` chooses `docs_dir`, `docs/`, or `.`.
   * `copy_book_content()` copies book Markdown and assets into `_build/docs/`, skips ignored directories/files, and removes conflicting `README.md` files when `index.md` exists in the same folder.
   * `rewrite_markdown_links()` normalizes `index.md` ↔ `README.md` and directory links across Markdown files while leaving code blocks and code spans untouched.
   * Copies `reader/` into `_build/docs/_reader/`.
   * Deep-merges `mkdocs.base.yml` with the book's `mkdocs.yml`, injects `_reader/css/reader-screen.css`, `_reader/css/print-<a4|legal>.css`, and `_reader/js/reader.js`, and runs either `normalize_nav_paths()` (manual `nav:`) or `build_auto_nav()` (auto `nav:`).
   * Writes `_build/mkdocs.yml`.
4. **Build and publish:** `mkdocs gh-deploy --config-file _build/mkdocs.yml --force --clean` builds `_build/site/` and pushes it to the book repository's `gh-pages` branch.

## Customizing `md-reader` Globally

* **Colors & UI tokens:** Light and dark palette variables (`--reader-nav-bg`, `--reader-toc-bg`, `--reader-h2-bg`, `--reader-callout-bg`, etc.) are grouped under `[data-md-color-scheme="default"]` and `[data-md-color-scheme="slate"]` in `reader/css/reader-screen.css`.
* **Interactive controls:** `reader/js/reader.js` hooks into `document$.subscribe(mountUI)` so controls re-mount cleanly across Material for MkDocs instant navigation swaps.
* **Print styling:** Edit `reader/css/print-a4.css` or `reader/css/print-legal.css`; every book deployed after your commit inherits the updated stylesheets automatically.

---

**Previous:** [5. Local Preview & Troubleshooting](05_local_preview_and_troubleshooting.md) · **Back to:** [Overview](README.md)
