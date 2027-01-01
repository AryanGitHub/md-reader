# md-reader User Guide

> **What this guide covers:** Everything you need to turn any folder of Markdown notes, study guides, or chapters into a clean online book and printable PDF—without copying theme files, CSS, or JavaScript into your content repo.

Welcome! **`md-reader`** separates **your writing** from **the website reader engine**:

* **Your book repository** holds only `.md` files, images, and a tiny GitHub workflow file (plus an optional `mkdocs.yml`).
* **This `md-reader` repository** supplies the Material for MkDocs theme setup, desktop/mobile reading controls, A4 & Legal print stylesheets, and the staging script (`scripts/prepare_site.py`).

When you push Markdown changes to your book repository, GitHub Actions pulls `md-reader`, combines your notes with the reader UI, and publishes the site to GitHub Pages automatically.

## Guide Map

Read in order if you are setting up your first book, or jump straight to what you need:

| Guide | What you will learn |
| --- | --- |
| [1. Quick Start](01_quick_start.md) | Set up a brand-new book repository and deploy it to GitHub Pages in ~2 minutes. |
| [2. Organizing Content & Links](02_organizing_content.md) | Where to put `.md` files, how folders turn into sidebar sections, and how `README.md` links work. |
| [3. Configuration & Workflow Inputs](03_configuration.md) | Customize `site_name`, `print_size`, `nav:`, extra CSS/JS, and GitHub Actions options. |
| [4. Writing, Styling & Printing](04_writing_and_printing.md) | Use metadata cards, callouts, language code headers, `<div class="page-break"></div>`, and Obsidian PDF snippets. |
| [5. Local Preview & Troubleshooting](05_local_preview_and_troubleshooting.md) | Preview books on your own machine, run strict link checks, and fix common mistakes. |
| [6. How `md-reader` Works](06_how_md_reader_works.md) | Architecture walkthrough of the staging pipeline, CSS/JS controls, and how to update the engine safely. |

## Try Previewing This Guide With `md-reader`

Because this `docs/` folder follows `md-reader` conventions, you can even stage this repository itself as a local preview:

```bash
python3 scripts/prepare_site.py --book-dir . --out-dir _build
mkdocs serve -f _build/mkdocs.yml
```
