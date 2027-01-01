# md-reader

A reusable **Material for MkDocs** web and print reader engine for Markdown books, study guides, technical notes, and printable A4/Legal reference sheets.

Keep your content repositories pure Markdown—without duplicating theme config, CSS, or JavaScript—and publish them to GitHub Pages with a single reusable GitHub Actions workflow call. Update the reader once here, and every book repository picks up the improvements on its next deploy.

## Features

* **Desktop & Tablet Reading UX:** Light/Dark mode toggle, live `Project > Page > Section` header breadcrumb, collapsible **Hide menu** button, **Compact / Wide** reading-width toggle, **`A− / 100% / A+`** font scaling (`85%`–`130%`, persisted in `localStorage`), top reading-progress bar, and quick `↑ Top` & `Print` actions.
* **Mobile UX:** Floating bottom-right **`TOC`** button opening a slide-in right drawer with finger-tracking swipe-to-close, plus horizontal-scroll cues on wide tables.
* **Code, Callouts & Tables:** Language header strips (`BASH`, `PYTHON`, `YAML`, etc.), copy-safe line numbers (omitted on `text`/`plaintext`/unlabeled blocks), zebra line shading, hover line highlights, callout cards, metadata headers, and row-hover tables.
* **A4 & Legal Print Support:** Dedicated `print-a4.css` (`210mm × 297mm`) and `print-legal.css` (`8.5in × 14in`) stylesheets with `<div class="page-break"></div>` support—also usable standalone as Obsidian PDF export CSS snippets.
* **Zero-Config Staging:** Automatically discovers content directories, builds naturally sorted sidebars from folders and `# Heading` titles if `nav:` is omitted, and resolves GitHub-native `README.md` / folder links so strict MkDocs builds succeed cleanly.

## Documentation & Step-by-Step Guides

Looking for an easy walkthrough? Check the [`docs/`](docs/README.md) guide folder:

* [Overview & Guide Map](docs/README.md)
* [1. Quick Start: Publish a Book in 2 Minutes](docs/01_quick_start.md)
* [2. Organizing Content, Folders & Links](docs/02_organizing_content.md)
* [3. Configuring `mkdocs.yml` & GitHub Actions](docs/03_configuration.md)
* [4. Writing, Styling & A4 / Legal Printing](docs/04_writing_and_printing.md)
* [5. Local Preview & Troubleshooting](docs/05_local_preview_and_troubleshooting.md)
* [6. How `md-reader` Works Under the Hood](docs/06_how_md_reader_works.md)

## Quick Start (GitHub Pages in 2 Minutes)

Create a repository containing your Markdown files (at the repo root, inside `docs/`, or grouped into chapter subdirectories) and add the starter files from [`templates/new-book/`](templates/new-book/):

1. **`.github/workflows/deploy.yml`**
   ```yaml
   name: Deploy Book
   on:
     push:
       branches: [main]
     workflow_dispatch:
   permissions:
     contents: write
   jobs:
     deploy:
       uses: AryanGitHub/md-reader/.github/workflows/deploy-book.yml@main
   ```
   > **Note:** Keep `AryanGitHub/md-reader` public on GitHub so GitHub Actions in any book repository (public or private) can check out `_reader_repo` without a personal access token.

2. **`mkdocs.yml`** *(optional — if omitted, `site_name` defaults to the prettified repository directory name and the sidebar is auto-generated)*
   ```yaml
   site_name: My Book Title
   site_url: https://your-username.github.io/my-book/
   print_size: a4   # "a4" (default) or "legal"
   ```

3. Push to `main`, then in your book repository enable **Settings → Pages → Source: Deploy from a branch → `gh-pages`**.

## How Content Staging Works

[`scripts/prepare_site.py`](scripts/prepare_site.py) stages any Markdown repository into an isolated `_build/` workspace merged with [`mkdocs.base.yml`](mkdocs.base.yml):

* **Content Directory Discovery:**
  1. Uses `docs_dir` from your `mkdocs.yml` if explicitly set to a subfolder.
  2. Otherwise uses `docs/` if it exists and contains `.md` files.
  3. Otherwise stages from the repository root while ignoring build/tooling directories (`.git`, `.github`, `.obsidian`, `.venv`, `venv`, `node_modules`, `__pycache__`, `site`, `_build`, `_reader`, `_reader_repo`) and root config/manifest files (`mkdocs.yml`, `book.yml`, `requirements.txt`, `pyproject.toml`, `package.json`, `package-lock.json`, `LICENSE*`).
* **Automatic vs. Manual Sidebar (`nav`):**
  * **Omit `nav:`** to auto-generate the sidebar in natural sort order (`2_...` before `10_...`). `index.md` or `README.md` at root or inside any subfolder is pinned first as `Overview`, and page labels come from each file's first `# H1` heading outside fenced code blocks (falling back to prettified filenames).
  * **Include `nav:`** in `mkdocs.yml` whenever you want custom grouping or labels.
* **GitHub-Native `README.md` & Link Resolution:**
  * `README.md` files stay `README.md` across both the root and subfolders (MkDocs renders both `README.md` and `index.md` to `index.html`).
  * Mismatched relative links (`index.md` ↔ `README.md` and folder links such as `chapter/`, `./`, `../`) in Markdown links, reference definitions, HTML `<a href="...">` tags, and manual `nav:` entries are resolved against staged files so GitHub-friendly repos pass `mkdocs build --strict`. Code blocks, inline backtick spans, `<pre>`/`<code>` blocks, images, external URLs, and `/...` paths are left untouched.
  * If a directory contains both `index.md` and `README.md`, `index.md` takes precedence in `_build/docs/` and links targeting the dropped `README.md` are rewritten to `index.md`.

## Configuration Reference

### Book `mkdocs.yml`

Any standard Material for MkDocs setting in your book's `mkdocs.yml` is deep-merged onto [`mkdocs.base.yml`](mkdocs.base.yml) (`extra_css` and `extra_javascript` append after the `md-reader` assets):

| Key | Description | Default |
| --- | --- | --- |
| `site_name` | Site header title | Prettified book folder name |
| `site_url` | Canonical GitHub Pages URL | Unset |
| `print_size` | Print stylesheet: `a4` or `legal` (top-level or under `extra.print_size`) | `a4` |
| `docs_dir` | Subfolder containing Markdown sources | Auto-detected (`docs/` or `.`) |
| `nav` | Custom sidebar structure | Auto-generated |
| `extra_css` / `extra_javascript` | Additional stylesheets or scripts appended after reader assets | `[]` |

### Reusable Workflow Inputs

Caller workflows can override defaults in [`.github/workflows/deploy-book.yml`](.github/workflows/deploy-book.yml) via `with:`:

| Input | Description | Default |
| --- | --- | --- |
| `reader_ref` | Branch or tag of `AryanGitHub/md-reader` to check out | `main` |
| `python_version` | Python version used in GitHub Actions | `3.12` |
| `print_size` | Override print stylesheet (`a4` or `legal`) | `""` |
| `site_url` | Override `site_url` | `""` |
| `extra_packages` | Space-separated extra `pip` packages to install alongside `mkdocs-material` | `""` |

## Authoring & Print Conventions

* **Metadata Card:** A blockquote placed immediately beneath a page's `# H1` heading renders as a compact metadata card on screen.
* **Callout Cards:** Any other blockquote renders with an accent border and subtle tinted background on screen.
* **Print Page Breaks:** Insert `<div class="page-break"></div>` anywhere you want a forced page break when printing to A4/Legal PDF (on screen it renders as a subtle *"Next printed page"* divider, and a blockquote immediately following it renders as a continuation banner).
* **Standalone Obsidian Snippets:** [`reader/css/print-a4.css`](reader/css/print-a4.css) and [`reader/css/print-legal.css`](reader/css/print-legal.css) can also be dropped directly into `<Vault>/.obsidian/snippets/` for A4 or US Legal PDF exports from Obsidian.

## Local Preview & Validation

Install `mkdocs-material` once:

```bash
pip install mkdocs-material
```

Stage a book repository and preview or strictly validate the build locally:

```bash
python3 path/to/md-reader/scripts/prepare_site.py \
  --book-dir path/to/your-book \
  --out-dir _build

# Live local server
mkdocs serve -f _build/mkdocs.yml

# Strict validation (catches broken links and missing nav targets)
mkdocs build --strict -f _build/mkdocs.yml
```

CLI options for [`scripts/prepare_site.py`](scripts/prepare_site.py):

* `--book-dir` — Path to the book/content repository (default: `.`)
* `--reader-dir` — Path to the `md-reader` repository (default: auto-detected from script path)
* `--out-dir` — Staging output directory (default: `_build`)
* `--print-size` — Override print stylesheet (`a4` or `legal`)
* `--site-url` — Override `site_url`

## Repository Structure

```text
md-reader/
├── .github/workflows/
│   └── deploy-book.yml       # Reusable GitHub Actions deploy workflow
├── docs/                     # Beginner-friendly user guides (previewable with md-reader)
├── mkdocs.base.yml           # Shared Material theme, extensions & asset defaults
├── reader/
│   ├── css/
│   │   ├── reader-screen.css # Screen reading UI & theme tokens
│   │   ├── print-a4.css      # A4 (210mm × 297mm) print stylesheet
│   │   └── print-legal.css   # Legal (8.5in × 14in) print stylesheet
│   └── js/
│       └── reader.js         # Interactive controls, progress bar & mobile TOC drawer
├── scripts/
│   └── prepare_site.py       # Content staging, link normalization & auto-nav generator
└── templates/
    └── new-book/             # Starter workflow, README.md & mkdocs.yml for new books
```
