# 3. Configuring `mkdocs.yml` & GitHub Actions

> **Goal:** Customize your book's title, URL, print paper size, extra CSS/JS, and GitHub Actions workflow without copying base configuration files.

## `mkdocs.yml` Options in Your Book Repo

Your book's `mkdocs.yml` is completely optional. When present, `scripts/prepare_site.py` merges it on top of `mkdocs.base.yml`.

```yaml
site_name: Systems Study Guide
site_url: https://your-username.github.io/systems-guide/
print_size: legal   # "a4" (default) or "legal"

# Optional: point to a custom Markdown subfolder
# docs_dir: chapters

# Optional: add your own CSS/JS after md-reader's defaults
# extra_css:
#   - styles/custom.css
# extra_javascript:
#   - js/custom.js
```

| Key | Purpose | Default |
| --- | --- | --- |
| `site_name` | Site title shown in the top bar and browser tab | Prettified book folder name |
| `site_url` | Canonical URL for your GitHub Pages site | Unset |
| `print_size` | Print stylesheet: `a4` (`210mm × 297mm`) or `legal` (`8.5in × 14in`); accepted at top level or under `extra.print_size` | `a4` |
| `docs_dir` | Subfolder containing Markdown sources | Auto-detected (`docs/` if it has `.md` files, else `.`) |
| `nav` | Custom sidebar structure | Auto-generated from folders and `# H1` headings |
| `extra_css` / `extra_javascript` | Extra stylesheets/scripts appended **after** `md-reader` assets | `[]` |

## Important Note When Overriding Theme or Extensions

`prepare_site.py` always preserves `md-reader`'s CSS/JS (`extra_css` and `extra_javascript` are appended onto the reader assets).

However, for other keys in `mkdocs.yml`, dictionaries merge recursively while **lists replace** the base list in `mkdocs.base.yml`. That means if you define `markdown_extensions:` or `theme.features:` yourself in your book's `mkdocs.yml`, include the base entries you still want to keep from `mkdocs.base.yml`:

* `markdown_extensions` in `mkdocs.base.yml`: `tables`, `toc` (`permalink: true`), `pymdownx.highlight` (`anchor_linenums: true`, `line_spans: __span`, `pygments_lang_class: true`, `linenums: true`, `linenums_style: pymdownx-inline`), `pymdownx.inlinehilite`, `pymdownx.superfences`.
* `theme.features` in `mkdocs.base.yml`: `navigation.instant`, `navigation.tracking`, `navigation.sections`, `navigation.path`, `navigation.top`, `navigation.footer`, `toc.follow`, `search.suggest`, `search.highlight`, `content.code.copy`.

## Changing Colors or Palette

You can override the light/dark Material colors in your book's `mkdocs.yml` without touching `md-reader`:

```yaml
theme:
  palette:
    - media: "(prefers-color-scheme: light)"
      scheme: default
      primary: indigo
      accent: teal
      toggle:
        icon: material/weather-night
        name: Switch to dark mode
    - media: "(prefers-color-scheme: dark)"
      scheme: slate
      primary: indigo
      accent: teal
      toggle:
        icon: material/weather-sunny
        name: Switch to light mode
```

## GitHub Actions Workflow Inputs

The reusable workflow `.github/workflows/deploy-book.yml` accepts inputs via `with:` in your book's `.github/workflows/deploy.yml`:

```yaml
jobs:
  deploy:
    uses: AryanGitHub/md-reader/.github/workflows/deploy-book.yml@main
    with:
      print_size: legal
      site_url: https://your-username.github.io/my-book/
      extra_packages: mkdocs-minify-plugin
```

| Input | Description | Default |
| --- | --- | --- |
| `reader_ref` | Branch, tag, or commit SHA of `AryanGitHub/md-reader` to check out | `"main"` |
| `python_version` | Python version installed in the GitHub Actions runner | `"3.12"` |
| `print_size` | Overrides `print_size` from `mkdocs.yml` (`a4` or `legal`) | `""` |
| `site_url` | Overrides `site_url` from `mkdocs.yml` | `""` |
| `extra_packages` | Space-separated extra `pip` packages installed alongside `mkdocs-material` | `""` |

> **Tip:** Priority for print paper size is: workflow input / `--print-size` CLI flag → top-level `print_size` in `mkdocs.yml` → `extra.print_size` in `mkdocs.yml` → `a4`.

---

**Previous:** [2. Organizing Content & Links](02_organizing_content.md) · **Next:** [4. Writing, Styling & Printing](04_writing_and_printing.md)
