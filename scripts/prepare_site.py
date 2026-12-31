#!/usr/bin/env python3
"""Stage any Markdown book or notes folder into an md-reader MkDocs workspace."""

from __future__ import annotations

import argparse
import os
import posixpath
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import quote as urlquote
from urllib.parse import unquote as urlunquote
from urllib.parse import urlsplit, urlunsplit

try:
    import yaml
except ImportError as exc:  # pragma: no cover - installed by mkdocs-material
    sys.exit(f"PyYAML is required (install mkdocs-material): {exc}")


IGNORED_DIR_NAMES = {
    "__pycache__",
}

IGNORED_TOP_DIRS = {
    ".git",
    ".github",
    ".obsidian",
    ".venv",
    "venv",
    "node_modules",
    "site",
    "_build",
    "_reader",
    "_reader_repo",
}

IGNORED_TOP_FILES = {
    "mkdocs.yml",
    "mkdocs.base.yml",
    "book.yml",
    "requirements.txt",
    "pyproject.toml",
    "package.json",
    "package-lock.json",
}

LEGACY_STYLE_FILES = {
    "cheatsheet-a4.css",
    "cheatsheet-legal.css",
    "cheatsheet-screen.css",
    "sidebar-toggle.js",
}


def natural_key(name: str) -> list[tuple[int, int | str]]:
    """Sort names so numeric prefixes like 2_foo come before 10_bar."""
    parts = re.split(r"(\d+)", name.lower())
    return [(0, int(p)) if p.isdigit() else (1, p) for p in parts if p]


def prettify_name(raw: str) -> str:
    """Convert a filename or folder name into a readable title."""
    stem = Path(raw).stem if raw.endswith(".md") else raw
    m = re.match(r"^(\d+)[._\-\s]+(.+)$", stem)
    prefix = f"{m.group(1)}. " if m else ""
    body = m.group(2) if m else stem
    words = re.sub(r"[_\-]+", " ", body).strip()
    return f"{prefix}{words.title()}" if words == words.lower() else f"{prefix}{words}"


def extract_h1(md_path: Path) -> str:
    """Return the first Markdown H1 heading outside fenced code blocks, if any."""
    in_fence = False
    try:
        text = md_path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return prettify_name(md_path.name)

    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if stripped.startswith("# "):
            title = stripped[2:].strip()
            # Strip trailing permanent link / markdown noise while keeping readability
            title = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", title)
            title = title.replace("`", "").strip()
            if title:
                return title
    return prettify_name(md_path.name)


def deep_merge_dict(base: dict, override: dict) -> dict:
    """Recursively merge dictionaries; override replaces lists and scalars."""
    merged = dict(base)
    for key, val in override.items():
        if isinstance(val, dict) and isinstance(merged.get(key), dict):
            merged[key] = deep_merge_dict(merged[key], val)
        else:
            merged[key] = val
    return merged


FENCE_OPEN_RE = re.compile(r"^[ ]{0,3}(`{3,}|~{3,})(.*)$")
REF_DEF_RE = re.compile(r"([ ]{0,3}\[(?:\\.|[^\]\n\\])+\]:[ \t]*)(<([^<>\n]+)>|([^\s\n]+))")
RAW_CODE_OPEN_RE = re.compile(r"<(pre|code)(?=[\s>/])", re.IGNORECASE)
HTML_A_OPEN_RE = re.compile(r"<a(?=\s)", re.IGNORECASE)
HTML_HREF_RE = re.compile(r"""((?<![\w-])href\s*=\s*)(?:"([^"]*)"|'([^']*)')""", re.IGNORECASE)


def _is_escaped(text: str, idx: int) -> bool:
    """Return True if the character at idx is preceded by an odd number of backslashes."""
    backslashes = 0
    pos = idx - 1
    while pos >= 0 and text[pos] == "\\":
        backslashes += 1
        pos -= 1
    return backslashes % 2 == 1


def _find_closing_backticks(text: str, start: int, tick_len: int) -> int:
    """Return the index after a closing run of exactly tick_len backticks, or -1."""
    needle = "`" * tick_len
    pos = start
    while pos < len(text):
        idx = text.find(needle, pos)
        if idx == -1:
            return -1
        end = idx + tick_len
        if (idx == 0 or text[idx - 1] != "`") and (end == len(text) or text[end] != "`"):
            return end
        while end < len(text) and text[end] == "`":
            end += 1
        pos = end
    return -1


def _find_matching_bracket(text: str, open_idx: int) -> int:
    """Find the closing ']' matching '[' at open_idx, skipping escapes and code spans."""
    depth = 1
    pos = open_idx + 1
    n = len(text)
    while pos < n:
        ch = text[pos]
        if ch == "\\":
            pos += 2
            continue
        if ch == "`":
            tick_len = 1
            while pos + tick_len < n and text[pos + tick_len] == "`":
                tick_len += 1
            close = _find_closing_backticks(text, pos + tick_len, tick_len)
            pos = close if close != -1 else pos + tick_len
            continue
        if ch == "[":
            depth += 1
        elif ch == "]":
            depth -= 1
            if depth == 0:
                return pos
        pos += 1
    return -1


def _parse_inline_destination(text: str, open_paren_idx: int) -> tuple[int, int, int, bool] | None:
    """Parse '(url ...)' starting at open_paren_idx; return (url_start, url_end, after_paren, is_angle)."""
    n = len(text)
    pos = open_paren_idx + 1
    while pos < n and text[pos] in " \t\r\n":
        pos += 1
    if pos >= n:
        return None

    if text[pos] == "<":
        url_start = pos + 1
        k = url_start
        while k < n:
            if text[k] in "\r\n":
                return None
            if text[k] == "\\" and k + 1 < n:
                k += 2
                continue
            if text[k] == ">":
                break
            k += 1
        if k >= n or text[k] != ">":
            return None
        url_end = k
        pos = k + 1
        is_angle = True
    else:
        url_start = pos
        depth = 0
        while pos < n:
            ch = text[pos]
            if ch == "\\" and pos + 1 < n:
                pos += 2
                continue
            if ch in " \t\r\n":
                break
            if ch == "(":
                depth += 1
            elif ch == ")":
                if depth == 0:
                    break
                depth -= 1
            pos += 1
        url_end = pos
        is_angle = False

    while pos < n and text[pos] in " \t\r\n":
        pos += 1

    # Optional link title ('...', "...", or (...))
    if pos < n and text[pos] in ('"', "'", "("):
        close_ch = ")" if text[pos] == "(" else text[pos]
        pos += 1
        while pos < n:
            if text[pos] == "\\" and pos + 1 < n:
                pos += 2
                continue
            if text[pos] == close_ch:
                pos += 1
                break
            pos += 1
        else:
            return None
        while pos < n and text[pos] in " \t\r\n":
            pos += 1

    if pos >= n or text[pos] != ")":
        return None
    return (url_start, url_end, pos + 1, is_angle)


def _pick_dir_index(staged_docs: Path, dir_rel: str) -> str | None:
    """Return 'index.md' or 'README.md' inside dir_rel under staged_docs if present."""
    base = "" if dir_rel in ("", ".") else dir_rel
    for name in ("index.md", "README.md"):
        rel = posixpath.join(base, name) if base else name
        if (staged_docs / rel).is_file():
            return rel
    return None


def rewrite_relative_doc_url(
    staged_docs: Path,
    raw_url: str,
    source_dir_rel: str = ".",
    quote_path: bool = True,
) -> str:
    """Resolve missing index.md/README.md or directory links against staged_docs."""
    if not raw_url or raw_url.startswith(("/", "\\", "#", "?")):
        return raw_url
    scheme, netloc, path, query, anchor = urlsplit(raw_url)
    if scheme or netloc or not path:
        return raw_url

    decoded_path = urlunquote(path)
    base_rel = "" if source_dir_rel in ("", ".") else source_dir_rel
    rel_from_root = posixpath.normpath(posixpath.join(base_rel, decoded_path))
    if rel_from_root == ".." or rel_from_root.startswith("../"):
        return raw_url

    target_rel: str | None = None
    if not decoded_path.endswith("/") and rel_from_root != ".":
        candidate = staged_docs / rel_from_root
        if candidate.is_file():
            return raw_url
        if candidate.is_dir():
            target_rel = _pick_dir_index(staged_docs, rel_from_root)
        else:
            name = posixpath.basename(rel_from_root)
            parent = posixpath.dirname(rel_from_root)
            alt_name = (
                "README.md"
                if name == "index.md"
                else ("index.md" if name == "README.md" else None)
            )
            if alt_name:
                alt_rel = posixpath.join(parent, alt_name) if parent else alt_name
                if (staged_docs / alt_rel).is_file():
                    target_rel = alt_rel
    else:
        dir_path = staged_docs if rel_from_root == "." else staged_docs / rel_from_root
        if dir_path.is_dir():
            target_rel = _pick_dir_index(staged_docs, rel_from_root)

    if not target_rel:
        return raw_url

    new_rel = posixpath.relpath(target_rel, "." if not base_rel else base_rel)
    if quote_path:
        new_rel = urlquote(new_rel, safe="/")
    return urlunsplit(("", "", new_rel, query, anchor))


def _rewrite_html_a_tag(tag_text: str, staged_docs: Path, source_dir_rel: str) -> str:
    """Rewrite href attribute inside an HTML <a ...> opening tag if needed."""
    def _replace(match: re.Match[str]) -> str:
        prefix = match.group(1)
        if match.group(2) is not None:
            quote_ch = '"'
            orig = match.group(2)
        else:
            quote_ch = "'"
            orig = match.group(3)
        rewritten = rewrite_relative_doc_url(staged_docs, orig, source_dir_rel)
        return f"{prefix}{quote_ch}{rewritten}{quote_ch}"

    return HTML_HREF_RE.sub(_replace, tag_text)


def _rewrite_chunk(chunk: str, staged_docs: Path, source_dir_rel: str) -> str:
    """Rewrite relative doc links in non-fenced Markdown text, skipping code spans."""
    out: list[str] = []
    i = 0
    n = len(chunk)

    while i < n:
        if i == 0 or chunk[i - 1] == "\n":
            m_ref = REF_DEF_RE.match(chunk, i)
            if m_ref:
                prefix = m_ref.group(1)
                if m_ref.group(3) is not None:
                    rewritten = rewrite_relative_doc_url(
                        staged_docs, m_ref.group(3), source_dir_rel, quote_path=False
                    )
                    out.append(f"{prefix}<{rewritten}>")
                else:
                    rewritten = rewrite_relative_doc_url(
                        staged_docs, m_ref.group(4), source_dir_rel, quote_path=True
                    )
                    out.append(f"{prefix}{rewritten}")
                i = m_ref.end()
                continue

        ch = chunk[i]
        if ch == "\\":
            out.append(chunk[i : i + 2])
            i += 2
            continue

        if ch == "`":
            tick_len = 1
            while i + tick_len < n and chunk[i + tick_len] == "`":
                tick_len += 1
            close = _find_closing_backticks(chunk, i + tick_len, tick_len)
            end = close if close != -1 else i + tick_len
            out.append(chunk[i:end])
            i = end
            continue

        if ch == "<":
            if chunk.startswith("<!--", i):
                end = chunk.find("-->", i + 4)
                end = n if end == -1 else end + 3
                out.append(chunk[i:end])
                i = end
                continue
            m_code = RAW_CODE_OPEN_RE.match(chunk, i)
            if m_code:
                tag = m_code.group(1)
                close_re = re.compile(rf"</{tag}\s*>", re.IGNORECASE)
                m_close = close_re.search(chunk, i)
                if m_close:
                    out.append(chunk[i : m_close.end()])
                    i = m_close.end()
                    continue
            if HTML_A_OPEN_RE.match(chunk, i):
                pos = i + 2
                in_quote: str | None = None
                while pos < n:
                    c = chunk[pos]
                    if in_quote:
                        if c == in_quote:
                            in_quote = None
                    elif c in ('"', "'"):
                        in_quote = c
                    elif c == ">":
                        pos += 1
                        break
                    pos += 1
                else:
                    pos = i + 1
                if pos > i + 1 and chunk[pos - 1] == ">":
                    out.append(_rewrite_html_a_tag(chunk[i:pos], staged_docs, source_dir_rel))
                    i = pos
                    continue

        if ch == "[":
            if i > 0 and chunk[i - 1] == "!" and not _is_escaped(chunk, i - 1):
                out.append(ch)
                i += 1
                continue
            close_bracket = _find_matching_bracket(chunk, i)
            if close_bracket != -1 and close_bracket + 1 < n and chunk[close_bracket + 1] == "(":
                parsed = _parse_inline_destination(chunk, close_bracket + 1)
                if parsed:
                    url_start, url_end, after_paren, is_angle = parsed
                    orig_url = chunk[url_start:url_end]
                    new_url = rewrite_relative_doc_url(
                        staged_docs, orig_url, source_dir_rel, quote_path=not is_angle
                    )
                    out.append(chunk[i:url_start])
                    out.append(new_url)
                    out.append(chunk[url_end:after_paren])
                    i = after_paren
                    continue

        out.append(ch)
        i += 1

    return "".join(out)


def rewrite_markdown_links(staged_docs: Path) -> None:
    """Normalize internal links across staged Markdown files against staged_docs."""
    for md_file in staged_docs.rglob("*.md"):
        try:
            text = md_file.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue

        rel_dir = md_file.relative_to(staged_docs).parent
        source_dir_rel = "." if rel_dir == Path(".") else rel_dir.as_posix()

        lines = text.splitlines(keepends=True)
        out_parts: list[str] = []
        chunk_lines: list[str] = []
        fence_char = ""
        fence_len = 0

        for line in lines:
            if not fence_char:
                m_open = FENCE_OPEN_RE.match(line.rstrip("\r\n"))
                if m_open:
                    marker, info = m_open.group(1), m_open.group(2)
                    if not (marker[0] == "`" and "`" in info):
                        if chunk_lines:
                            out_parts.append(
                                _rewrite_chunk("".join(chunk_lines), staged_docs, source_dir_rel)
                            )
                            chunk_lines.clear()
                        fence_char = marker[0]
                        fence_len = len(marker)
                        out_parts.append(line)
                        continue
                chunk_lines.append(line)
            else:
                out_parts.append(line)
                stripped = line.rstrip("\r\n")
                m_close = re.match(rf"^[ ]{{0,3}}{re.escape(fence_char)}{{{fence_len},}}[ \t]*$", stripped)
                if m_close:
                    fence_char = ""
                    fence_len = 0

        if chunk_lines:
            out_parts.append(_rewrite_chunk("".join(chunk_lines), staged_docs, source_dir_rel))

        updated = "".join(out_parts)
        if updated != text:
            md_file.write_text(updated, encoding="utf-8")


def normalize_nav_paths(nav_obj, staged_docs: Path):
    """Resolve index.md/README.md/directory references in manual nav against staged_docs."""
    if isinstance(nav_obj, list):
        return [normalize_nav_paths(item, staged_docs) for item in nav_obj]
    if isinstance(nav_obj, dict):
        return {k: normalize_nav_paths(v, staged_docs) for k, v in nav_obj.items()}
    if isinstance(nav_obj, str):
        return rewrite_relative_doc_url(staged_docs, nav_obj, source_dir_rel=".", quote_path=False)
    return nav_obj


def build_auto_nav(docs_dir: Path, rel_dir: Path = Path(".")) -> list:
    """Build an ordered MkDocs nav list from folders and Markdown files."""
    current = docs_dir / rel_dir
    entries: list = []

    files = sorted(
        [
            p
            for p in current.iterdir()
            if p.is_file() and p.suffix.lower() == ".md" and not p.name.startswith(".")
        ],
        key=lambda p: natural_key(p.name),
    )
    dirs = sorted(
        [
            p
            for p in current.iterdir()
            if p.is_dir() and not p.name.startswith(".") and p.name != "_reader"
        ],
        key=lambda p: natural_key(p.name),
    )

    # Place index.md / README.md first inside root or section folder
    pinned_names = ("index.md", "README.md")
    pinned = [p for name in pinned_names for p in files if p.name == name]
    if pinned:
        first = pinned[0]
        rel_posix = (rel_dir / first.name).as_posix() if rel_dir != Path(".") else first.name
        entries.append({"Overview": rel_posix})
        files = [p for p in files if p != first]

    for md_file in files:
        rel_posix = (rel_dir / md_file.name).as_posix() if rel_dir != Path(".") else md_file.name
        entries.append({extract_h1(md_file): rel_posix})

    for sub in dirs:
        sub_rel = rel_dir / sub.name if rel_dir != Path(".") else Path(sub.name)
        sub_items = build_auto_nav(docs_dir, sub_rel)
        if sub_items:
            entries.append({prettify_name(sub.name): sub_items})

    return entries


def find_source_dir(book_dir: Path, book_cfg: dict) -> Path:
    """Determine where the book's Markdown content lives."""
    configured = book_cfg.get("docs_dir")
    if isinstance(configured, str) and configured not in ("", "."):
        candidate = (book_dir / configured).resolve()
        if candidate.is_dir() and candidate != book_dir.resolve():
            return candidate

    docs_sub = book_dir / "docs"
    if docs_sub.is_dir() and any(docs_sub.rglob("*.md")):
        return docs_sub

    return book_dir


def copy_book_content(source_dir: Path, staged_docs: Path) -> None:
    """Copy Markdown files and assets from source_dir into staged_docs."""
    staged_docs.mkdir(parents=True, exist_ok=True)
    for root, dirnames, filenames in os.walk(source_dir):
        root_path = Path(root)
        rel_root = root_path.relative_to(source_dir)
        is_top = rel_root == Path(".")

        # Prune dot-directories, Python caches, and build/tooling directories
        dirnames[:] = [
            d
            for d in dirnames
            if not d.startswith(".")
            and d not in IGNORED_DIR_NAMES
            and (not is_top or d not in IGNORED_TOP_DIRS)
        ]

        for fname in filenames:
            if fname.startswith("."):
                continue
            if is_top and fname in IGNORED_TOP_FILES:
                continue
            if rel_root == Path("styles") and fname in LEGACY_STYLE_FILES:
                continue
            if is_top and fname.lower().startswith("license"):
                continue

            src_file = root_path / fname
            dst_file = staged_docs / rel_root / fname
            dst_file.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_file, dst_file)

    # Prune empty directories (e.g. legacy styles/ if it only held old reader files)
    for root, dirnames, filenames in os.walk(staged_docs, topdown=False):
        p = Path(root)
        if p != staged_docs and not any(p.iterdir()):
            p.rmdir()

    # Keep README.md intact across root and subfolders (MkDocs serves both README.md and
    # index.md as index.html), but drop README.md when index.md exists in the same folder
    # to prevent MkDocs --strict duplicate-page warnings.
    for index_file in staged_docs.rglob("index.md"):
        conflict_readme = index_file.with_name("README.md")
        if conflict_readme.is_file():
            conflict_readme.unlink()


def main() -> None:
    parser = argparse.ArgumentParser(description="Stage a book repository for md-reader.")
    parser.add_argument("--book-dir", default=".", help="Path to the book/content repository")
    parser.add_argument(
        "--reader-dir",
        default=str(Path(__file__).resolve().parent.parent),
        help="Path to the md-reader repository",
    )
    parser.add_argument("--out-dir", default="_build", help="Staging output directory")
    parser.add_argument("--print-size", choices=["a4", "legal"], default=None)
    parser.add_argument("--site-url", default=None, help="Override site_url")
    args = parser.parse_args()

    book_dir = Path(args.book_dir).resolve()
    reader_dir = Path(args.reader_dir).resolve()
    out_dir = Path(args.out_dir).resolve()

    base_cfg = yaml.safe_load((reader_dir / "mkdocs.base.yml").read_text(encoding="utf-8")) or {}
    book_yml = book_dir / "mkdocs.yml"
    book_cfg = yaml.safe_load(book_yml.read_text(encoding="utf-8")) if book_yml.is_file() else {}
    book_cfg = book_cfg or {}

    # Resolve print stylesheet choice (a4 or legal)
    book_extra = book_cfg.get("extra") if isinstance(book_cfg.get("extra"), dict) else {}
    print_size = (
        args.print_size
        or book_cfg.get("print_size")
        or book_extra.get("print_size")
        or "a4"
    )
    print_size = str(print_size).strip().lower()
    if print_size not in ("a4", "legal"):
        sys.exit(f"Unsupported print_size '{print_size}' (expected 'a4' or 'legal').")

    source_dir = find_source_dir(book_dir, book_cfg)
    if out_dir.exists():
        shutil.rmtree(out_dir)
    staged_docs = out_dir / "docs"

    copy_book_content(source_dir, staged_docs)
    rewrite_markdown_links(staged_docs)
    shutil.copytree(reader_dir / "reader", staged_docs / "_reader")

    # Merge base reader config + book overrides
    merged = deep_merge_dict(base_cfg, book_cfg)
    merged["docs_dir"] = "docs"
    merged["site_dir"] = "site"
    if args.site_url:
        merged["site_url"] = args.site_url
    if "site_name" not in book_cfg:
        merged["site_name"] = prettify_name(book_dir.name)

    # Strip helper keys unknown to MkDocs
    merged.pop("print_size", None)
    if isinstance(merged.get("extra"), dict):
        merged["extra"].pop("print_size", None)

    # Build extra_css / extra_javascript: always include reader assets first, then book extras
    print_css = f"_reader/css/print-{print_size}.css"
    extra_css = ["_reader/css/reader-screen.css", print_css]
    for item in book_cfg.get("extra_css") or []:
        if Path(item).name in LEGACY_STYLE_FILES or item in extra_css:
            continue
        extra_css.append(item)
    merged["extra_css"] = extra_css

    extra_js = ["_reader/js/reader.js"]
    for item in book_cfg.get("extra_javascript") or []:
        if Path(item).name in LEGACY_STYLE_FILES or item in extra_js:
            continue
        extra_js.append(item)
    merged["extra_javascript"] = extra_js

    # Preserve manual nav if provided; otherwise auto-generate from staged docs
    if "nav" in book_cfg and book_cfg["nav"]:
        merged["nav"] = normalize_nav_paths(book_cfg["nav"], staged_docs)
    else:
        merged["nav"] = build_auto_nav(staged_docs)

    out_yml = out_dir / "mkdocs.yml"
    out_yml.write_text(
        yaml.safe_dump(merged, sort_keys=False, allow_unicode=True),
        encoding="utf-8",
    )
    print(f"Prepared site in {out_dir} (source={source_dir}, print={print_size})")


if __name__ == "__main__":
    main()
