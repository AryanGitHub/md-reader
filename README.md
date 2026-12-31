# md-reader

A reusable **Material for MkDocs** web reader for books, study guides, and printable A4/Legal cheat sheets—completely decoupled from your content repositories.

Every book lives in its own clean Markdown repository and uses `md-reader` via a single GitHub Actions `workflow_call` line. Update the reader once here, and every book gets the upgrade on its next deploy.

## Features Included

* **Desktop & Tablet UX:** Light/Dark toggle, live `Project > Page > Section` header breadcrumb, collapsible **Hide Menu** button, **Compact / Wide** reading-width toggle, **`A− / 100% / A+`** font scale, top reading-progress bar, `↑ Top` & `Print` quick actions.
* **Mobile UX:** Floating bottom-right **`TOC`** button + slide-in right drawer with finger-tracking swipe-to-close and horizontal-scroll table cues.
* **Code & Tables:** Language header strips (`BASH`, `PYTHON`, `INI`, etc.), copy-safe line numbers (skipped on `text`/unlabeled diagrams), zebra line shading, hover line highlights, callout cards, and row-hover tables.
* **A4 & Legal Print:** Dedicated `print-a4.css` and `print-legal.css` print stylesheets with `<div class="page-break"></div>` support.

## Repository Structure

```text
md-reader/
├── mkdocs.base.yml                # Shared Material theme, extensions & assets
├── reader/
│   ├── css/
│   │   ├── reader-screen.css      # Screen reading UI
│   │   ├── print-a4.css           # A4 page-wise print CSS
│   │   └── print-legal.css        # Legal page-wise print CSS
│   └── js/
│       └── reader.js              # Interactive reader controls
├── scripts/
│   └── prepare_site.py            # Stages any book repo + auto-builds nav if omitted
├── templates/
│   ├── new-book/                  # Minimal starter files for a new book repo
│   └── cheatsheets/               # Drop-in config/workflow for AryanGitHub/cheatsheets
└── .github/workflows/
    └── deploy-book.yml            # Reusable deploy workflow called by book repos
```

## Step 1: Publish `md-reader` Once

Make `AryanGitHub/md-reader` a **public** GitHub repository (required so GitHub Actions in any book repo—public or private—can check out `_reader_repo` without a personal token):

```bash
cd md-reader
git init -b main
git add -A
git commit -m "Initial standalone md-reader engine"
git remote add origin https://github.com/AryanGitHub/md-reader.git
git push -u origin main
```

## Step 2: Port Any New Book in 2 Minutes

Create a repository containing your Markdown files (either at the root, inside `docs/`, or grouped into chapter folders with images) plus the two starter files from `templates/new-book/`:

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
2. **`mkdocs.yml`** *(optional — if omitted, `site_name` comes from the repo name)*
   ```yaml
   site_name: My Book Title
   site_url: https://aryangithub.github.io/my-book/
   print_size: a4   # or "legal"
   ```
   * **Manual or Auto Sidebar:** Add `nav:` if you want custom grouping/labels (like `cheatsheets`), or **leave `nav:` out** and `prepare_site.py` builds the sidebar automatically in natural order from `README.md` / `index.md`, `# Heading` titles, and subdirectories.
3. Push to `main`, then in the book repo enable **Settings → Pages → Source: Deploy from a branch → `gh-pages`**.

## Migrating `cheatsheets` Later (Optional)

Once `AryanGitHub/md-reader` is pushed to GitHub, `cheatsheets` only needs its `.md` files plus the two tiny files in `templates/cheatsheets/` (and you can delete its local `styles/` copy).

## Local Preview (When `mkdocs-material` Is Installed)

```bash
python3 path/to/md-reader/scripts/prepare_site.py \
  --book-dir path/to/your-book \
  --out-dir /tmp/book-preview

mkdocs serve -f /tmp/book-preview/mkdocs.yml
```
