# 5. Local Preview & Troubleshooting

> **Goal:** Preview any book locally on your computer, catch broken links early with `--strict`, and diagnose common setup issues.

## Install `mkdocs-material` Locally

Install once on your machine (includes `mkdocs`, `pymdown-extensions`, and `PyYAML`):

```bash
pip install mkdocs-material
```

## Stage & Preview a Book

Run `scripts/prepare_site.py` pointing `--book-dir` at your book repository and `--out-dir` at a temporary staging directory:

```bash
python3 path/to/md-reader/scripts/prepare_site.py \
  --book-dir path/to/your-book \
  --out-dir _build

mkdocs serve -f _build/mkdocs.yml
```

Then open the local URL printed by `mkdocs serve` (usually `http://127.0.0.1:8000`).

> **Note:** Remember to re-run `prepare_site.py` after editing Markdown files in your book repository, because `mkdocs serve` watches the staged `_build/docs/` copy rather than your original folder.

## CLI Reference for `prepare_site.py`

| Flag | Default | Description |
| --- | --- | --- |
| `--book-dir` | `.` | Path to the book/content repository |
| `--reader-dir` | Parent of `scripts/` | Path to the `md-reader` repository |
| `--out-dir` | `_build` | Output directory where `docs/` and merged `mkdocs.yml` are staged |
| `--print-size` | From `mkdocs.yml` or `a4` | Override print stylesheet (`a4` or `legal`) |
| `--site-url` | From `mkdocs.yml` | Override `site_url` |

## Validate Links With `--strict`

Before pushing to GitHub, run a strict MkDocs build to fail on any broken relative links, missing images, or invalid `nav:` entries:

```bash
mkdocs build --strict -f _build/mkdocs.yml
```

## Common Issues & Fixes

### GitHub Actions fails to check out `_reader_repo`

* **Cause:** `AryanGitHub/md-reader` is private, or the workflow points to a non-existent branch/tag.
* **Fix:** Keep the `md-reader` repository **public** on GitHub and verify `@main` (or your `reader_ref`) exists.

### GitHub Pages shows a 404 or old README instead of the site

* **Cause:** GitHub Pages is still serving from `main` instead of `gh-pages`, or **Deploy Book** hasn't run yet.
* **Fix:** Check the **Actions** tab to confirm **Deploy Book** succeeded, then set **Settings → Pages → Source: Deploy from a branch → `gh-pages` (`/ (root)`)**.

### Code blocks lost line numbers or language headers after editing `mkdocs.yml`

* **Cause:** Adding `markdown_extensions:` in your book's `mkdocs.yml` replaced the default `markdown_extensions` list from `mkdocs.base.yml`.
* **Fix:** Copy the base `markdown_extensions` block from `mkdocs.base.yml` into your book's `mkdocs.yml` before appending new extensions.

### `mkdocs build --strict` reports a missing page or broken link

* **Cause:** A link points to a missing `.md` file, a misspelled anchor, or a file outside the detected `docs_dir`.
* **Fix:** Check whether `docs/` exists in your repo—if `docs/` has `.md` files, `prepare_site.py` stages only `docs/` and ignores `.md` files at the repo root. Also verify relative paths match exact file casing on Linux.

---

**Previous:** [4. Writing, Styling & Printing](04_writing_and_printing.md) · **Next:** [6. How `md-reader` Works](06_how_md_reader_works.md)
