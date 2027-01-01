# 2. Organizing Content, Folders & Links

> **Goal:** Structure your book repository cleanly so it is easy to read both on GitHub and on the published `md-reader` website.

## Where `md-reader` Looks for Markdown Files

When `scripts/prepare_site.py` stages your book, it checks three places in order:

1. **Explicit `docs_dir` in `mkdocs.yml`** — if you set `docs_dir: chapters` (any subfolder other than `.`), only that folder is copied.
2. **`docs/` subfolder** — if a `docs/` folder exists and contains at least one `.md` file, `docs/` is used automatically (so root project files like `README.md` or scripts stay out of the book).
3. **Repository root** — otherwise, the whole repository root is staged.

When staging from the repository root, `md-reader` automatically ignores common non-book files and folders:

* **Ignored folders:** `.git`, `.github`, `.obsidian`, `.venv`, `venv`, `node_modules`, `__pycache__`, `site`, `_build`, `_reader`, `_reader_repo`, plus any hidden folder starting with `.`.
* **Ignored top-level files:** `mkdocs.yml`, `mkdocs.base.yml`, `book.yml`, `requirements.txt`, `pyproject.toml`, `package.json`, `package-lock.json`, hidden files (`.gitignore`, etc.), and `LICENSE*` files.

## How the Automatic Sidebar Works

If you omit `nav:` from `mkdocs.yml`, `md-reader` builds the sidebar automatically:

* **Natural number sorting:** Files like `2_variables.md` appear *before* `10_functions.md` (not after `1_intro.md`).
* **Landing pages pinned first:** Inside the root or any subfolder, `index.md` or `README.md` is pinned at the top of that section and labeled **`Overview`**.
* **Readable titles from headings:** Each page's sidebar label comes from its first `# H1` heading (ignoring `#` comments inside code blocks).
  * If a page has no `# H1`, the filename is converted into a readable title—for example, `03_exit_codes.md` becomes `03. Exit Codes`.
* **Subfolders become collapsible groups:** Each subfolder becomes a sidebar section named after the folder (for example, `02_linux_cli/` becomes `02. Linux Cli`). Empty folders or folders without `.md` files are skipped.

```text
my-book/
├── README.md                  -> Overview
├── 01_basics.md               -> uses its "# Basics" H1 title
├── 02_pipes_and_filters.md    -> uses its "# Pipes & Filters" H1 title
└── 03_deep_dive/              -> section "03. Deep Dive"
    ├── README.md              -> Overview
    ├── 01_processes.md        -> uses its H1 title
    └── assets/diagram.png     -> copied as an image (not shown in sidebar)
```

## Using a Custom Sidebar (`nav:`)

If you want custom group names or a specific order that differs from filenames, add `nav:` to your `mkdocs.yml`:

```yaml
site_name: Linux & Shell Guide

nav:
  - Overview: README.md
  - Foundations:
      - "01. Shell Basics": 01_basics.md
      - "02. Pipes & Filters": 02_pipes_and_filters.md
  - Deep Dive:
      - Overview: 03_deep_dive/README.md
      - Processes: 03_deep_dive/01_processes.md
```

> **Tip:** Both `README.md` and `index.md` work in `nav:`—if your repo uses `README.md` and your `nav:` says `index.md` (or the reverse), `prepare_site.py` resolves it automatically to whichever file exists.

## Writing GitHub-Friendly Internal Links

You can write links that work naturally when browsing on GitHub, and `md-reader` ensures they also pass `mkdocs build --strict`:

* **Linking to landing pages:** `[Home](README.md)`, `[Back](../README.md#top)`, and `[Deep Dive](03_deep_dive/README.md)` work natively.
* **`index.md` ↔ `README.md` aliases:** If one page links to `index.md` or `03_deep_dive/index.md` while your repo only has `README.md` / `03_deep_dive/README.md` (or vice versa), `prepare_site.py` rewrites the staged link automatically.
* **Directory links:** GitHub-style folder links like `[Deep Dive](03_deep_dive/)` or `[Home](../)` are resolved to that folder's `index.md` or `README.md` during staging.
* **Code stays untouched:** Links inside fenced code blocks, inline backticks (`` `[Home](index.md)` ``), `<pre>`/`<code>` blocks, images (`![img](...)`), external `https://` links, and root-relative `/...` links are never modified.
* **If both `index.md` and `README.md` exist in the same folder:** MkDocs forbids two files compiling to the same `index.html`. `prepare_site.py` keeps `index.md` (matching MkDocs's own priority), drops the duplicate `README.md` from `_build/docs/`, and rewrites any internal links or `nav:` entries that pointed to that `README.md` over to `index.md`.

---

**Previous:** [1. Quick Start](01_quick_start.md) · **Next:** [3. Configuration & Workflow Inputs](03_configuration.md)
