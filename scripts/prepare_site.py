#!/usr/bin/env python3
"""Stage any Markdown book or notes folder into an md-reader MkDocs workspace."""

from __future__ import annotations

import argparse
import os
import re
import shutil
import sys
from pathlib import Path

try:
    import yaml
except ImportError as exc:  # pragma: no cover - installed by mkdocs-material
    sys.exit(f"PyYAML is required (install mkdocs-material): {exc}")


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


def normalize_nav_paths(nav_obj, renamed_root_readme: bool):
    """Map root README.md references to index.md when README.md was renamed."""
    if not renamed_root_readme:
        return nav_obj
    if isinstance(nav_obj, list):
        return [normalize_nav_paths(item, True) for item in nav_obj]
    if isinstance(nav_obj, dict):
        return {k: normalize_nav_paths(v, True) for k, v in nav_obj.items()}
    if isinstance(nav_obj, str) and nav_obj == "README.md":
        return "index.md"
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


def copy_book_content(source_dir: Path, staged_docs: Path) -> bool:
    """Copy Markdown files and assets from source_dir into staged_docs."""
    staged_docs.mkdir(parents=True, exist_ok=True)
    for root, dirnames, filenames in os.walk(source_dir):
        root_path = Path(root)
        rel_root = root_path.relative_to(source_dir)
        is_top = rel_root == Path(".")

        # Prune dot-directories and build/tooling directories
        dirnames[:] = [
            d
            for d in dirnames
            if not d.startswith(".") and (not is_top or d not in IGNORED_TOP_DIRS)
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

    readme = staged_docs / "README.md"
    index = staged_docs / "index.md"
    if readme.is_file() and not index.exists():
        readme.rename(index)
        return True
    return False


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

    renamed_readme = copy_book_content(source_dir, staged_docs)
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
        merged["nav"] = normalize_nav_paths(book_cfg["nav"], renamed_readme)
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
