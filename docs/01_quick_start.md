# 1. Quick Start: Publish a Book in 2 Minutes

> **Goal:** Go from a folder of Markdown files to a live GitHub Pages site using `md-reader`, with zero CSS or theme files inside your book repository.

## Before You Start

* Your `md-reader` repository (for example, `AryanGitHub/md-reader`) must be **public** on GitHub so GitHub Actions inside any book repository—public or private—can check it out without extra tokens.
* Your book repository needs **GitHub Pages** enabled (done in Step 4 below).

## Step 1: Add Your Markdown Files

Put your `.md` files in your book repository. Even a simple layout like this works out of the box:

```text
my-notes/
├── README.md
├── 01_getting_started.md
├── 02_core_concepts.md
└── images/
    └── diagram.png
```

> You can copy the starter files directly from `templates/new-book/` if you are starting from scratch.

## Step 2: Add the Deploy Workflow

Create `.github/workflows/deploy.yml` in your book repository:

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

That single `uses:` line tells GitHub Actions to run `.github/workflows/deploy-book.yml` from `md-reader`.

> **Using your own fork?** Replace `AryanGitHub/md-reader` with `<your-github-username>/md-reader` in `.github/workflows/deploy.yml` (and in `.github/workflows/deploy-book.yml` if you fork the engine itself).

## Step 3: Add `mkdocs.yml` (Optional)

If you skip `mkdocs.yml`, `md-reader` still works: it uses your repository folder name as the site title, defaults to A4 printing, and builds the sidebar automatically.

To set your own title, URL, or paper size, create `mkdocs.yml` at the root of your book repository:

```yaml
site_name: My Study Notes
site_url: https://your-username.github.io/my-notes/
print_size: a4   # Use "legal" for US Legal printing
```

Notice there is **no `theme:` or `markdown_extensions:` boilerplate**—`md-reader` supplies all of that automatically.

## Step 4: Push and Enable GitHub Pages

1. Commit and push to `main`:
   ```bash
   git add -A
   git commit -m "Set up book with md-reader"
   git push -u origin main
   ```
2. Open the **Actions** tab in your GitHub repository and wait for **Deploy Book** to finish (it creates the `gh-pages` branch).
3. Go to **Settings → Pages**:
   * **Source:** `Deploy from a branch`
   * **Branch:** `gh-pages` / `/ (root)`
4. Open the published URL shown at the top of **Settings → Pages**.

---

**Next:** [2. Organizing Content & Links](02_organizing_content.md) explains how folders, filenames, `# H1` headings, and GitHub links turn into your site navigation.
