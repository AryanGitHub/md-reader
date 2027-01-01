# 4. Writing, Styling & A4 / Legal Printing

> **Goal:** Take advantage of `md-reader`'s built-in screen reader UI, Markdown styling conventions, and print/PDF layouts.

## Reader UI Controls (Automatic on Every Page)

Every page built with `md-reader` includes interactive reading controls powered by `reader/js/reader.js` and `reader/css/reader-screen.css`:

* **Light / Dark Mode:** Sun/moon toggle in the header (respects OS light/dark preference on first visit).
* **Live Breadcrumb:** On tablet/desktop widths, the header shows `Project > Page > Current H2 Section` as you scroll.
* **Hide Menu (Desktop):** Collapses the left navigation sidebar and centers the reading column. Saved in `localStorage`.
* **Compact / Wide (Desktop):** Switches between a focused `52rem` reading column (`Compact`) and full available width (`Wide`). Saved in `localStorage`.
* **Font Scale (`A− / 100% / A+`):** Adjusts body and table font scale across `85%`, `92%`, `100%`, `110%`, `120%`, and `130%`. Saved in `localStorage`.
* **Reading Progress & Quick Actions:** Top `4px` progress bar, plus `↑ Top` and `Print` buttons in the right TOC panel.
* **Mobile TOC Drawer:** On narrow screens (`< 60em`), a floating bottom-right **`TOC`** button opens a slide-in drawer (close via `×`, backdrop tap, `Escape`, or swiping right), and wide tables show a `Swipe table →` indicator with edge scroll shadows.

## Markdown Authoring Conventions

### 1. Metadata Card Under H1

A blockquote placed **directly under** a page's `# H1` heading renders as a compact metadata card on screen:

```markdown
# File Permissions & Ownership

> **Topic:** Linux CLI · **Level:** Beginner · **Print:** 2 pages (A4)
```

### 2. Callout Cards

Any other blockquote anywhere on the page renders with an accent left border and subtle tinted card background on screen:

```markdown
> **Tip:** Always test permissions on a non-root user account first.
```

### 3. Code Blocks & Language Header Strips

Fenced code blocks get an uppercase language header bar, zebra line striping, line numbers, hover line highlights, and a copy button that copies clean code *without* line numbers.

* **Named languages with header strips:** `bash` (`BASH`), `sh` (`SHELL`), `ini` (`INI / SYSTEMD`), `text` (`OUTPUT / DIAGRAM`), `yaml`, `json`, `python`/`py`, `javascript`/`js`, `typescript`/`ts`, `c`, `cpp`, `rust`, `go`, `java`, `sql`, `html`, `css`, `toml`, `xml`, `diff`, `dockerfile`, `markdown`/`md`.
* **Plain output & ASCII diagrams:** Use ```` ```text ```` (shows `OUTPUT / DIAGRAM`) or an unlabeled fence ```` ``` ````—line numbers are automatically hidden on `text`, `plaintext`, and unlabeled code blocks so diagrams and terminal output stay clean.

## Printing & Page Breaks (A4 / US Legal)

`md-reader` includes two print stylesheets:

* `reader/css/print-a4.css` — **A4 portrait** (`210mm × 297mm`, `9mm 10mm` margins, compact `8.2pt` body typography).
* `reader/css/print-legal.css` — **Legal portrait** (`8.5in × 14in`, `10mm 11mm` margins, `9pt` body typography).

### Adding Page Breaks

Put `<div class="page-break"></div>` wherever you want a forced new page in printed output or PDF exports:

```markdown
End of page 1 summary.

<div class="page-break"></div>

> **Page 2:** Advanced Flags & Examples

## Advanced Flags
```

* **On screen:** `<div class="page-break"></div>` draws a subtle dashed divider labeled `Next printed page`, and a blockquote placed immediately after it renders as a slim continuation banner.
* **When printing (`Print` button or `Ctrl+P`):** The screen divider disappears, the browser starts a fresh page, and navigation/TOC chrome is hidden.

### Using Print CSS Directly in Obsidian

Both `reader/css/print-a4.css` and `reader/css/print-legal.css` also work standalone as Obsidian CSS snippets:

1. Copy `reader/css/print-a4.css` (or `print-legal.css`) into `<YourVault>/.obsidian/snippets/`.
2. Enable **only** that snippet under **Settings → Appearance → CSS snippets**.
3. Run **Export to PDF** with matching page size (**A4** or **Legal**) and **Margins: Minimum/Default**.

---

**Previous:** [3. Configuration & Workflow Inputs](03_configuration.md) · **Next:** [5. Local Preview & Troubleshooting](05_local_preview_and_troubleshooting.md)
