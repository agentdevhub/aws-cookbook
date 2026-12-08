#!/usr/bin/env python3
"""Export Hugo book directory to PDF using pdf-book-exporter + custom scripts/book.typ (with author avatar)."""
from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
import time
from pathlib import Path

from pdf_book_exporter.assets import Assets
from pdf_book_exporter.book import load_book
from pdf_book_exporter.build import (
    PANDOC_FORMAT,
    TEMPLATES,
    BuildError,
    BuildOptions,
    _print_typst_diagnostics,
    _run,
    _warn_missing_cjk_font,
    installed_fonts,
    render_main_typ,
    render_markdown,
    typ_str,
)


def build_pdf(book_dir: Path, output_path: Path, offline: bool = True, verbose: bool = False) -> Path:
    started = time.time()
    book_dir = book_dir.resolve()
    scripts_dir = book_dir / "scripts"
    opts = BuildOptions(output=output_path, offline=offline, verbose=verbose)
    book = load_book(book_dir, include_drafts=False)
    cfg = book.config

    workdir = Path(tempfile.mkdtemp(prefix="aws-cookbook-pdf-"))
    try:
        assets = Assets(book.directory, workdir, offline=offline)
        cover_src = cfg.cover
        backcover_src = cfg.backcover
        cover = assets.add_source(cover_src, prefix="cover-") if cover_src else None
        backcover = assets.add_source(backcover_src, prefix="backcover-") if backcover_src else None

        raw_book = cfg.raw.get("book") if isinstance(cfg.raw.get("book"), dict) else {}
        avatar_rel = raw_book.get("author_avatar") or cfg.raw.get("author_avatar")
        avatar_src = None
        if avatar_rel:
            p = Path(str(avatar_rel))
            if not p.is_absolute():
                p = book_dir / p
            if p.is_file():
                avatar_src = str(p)
        author_avatar = assets.add_source(avatar_src, prefix="avatar-") if avatar_src else None

        (workdir / "body.md").write_text(render_markdown(book, assets), encoding="utf-8")
        custom_template = scripts_dir / "book.typ"
        shutil.copyfile(custom_template if custom_template.is_file() else (TEMPLATES / "book.typ"), workdir / "book.typ")

        installed = installed_fonts(opts.font_paths)
        _warn_missing_cjk_font(book, opts, installed)
        main_typ = render_main_typ(book, opts, cover, backcover, installed)
        if author_avatar:
            main_typ = main_typ.replace(
                f"  author: {typ_str(cfg.author)},\n",
                f"  author: {typ_str(cfg.author)},\n  author-avatar: {typ_str(author_avatar)},\n",
                1,
            )
        (workdir / "main.typ").write_text(main_typ, encoding="utf-8")

        _run(
            [
                "pandoc",
                str(workdir / "body.md"),
                "-f", PANDOC_FORMAT,
                "-t", "typst",
                "--wrap=none",
                f"--lua-filter={TEMPLATES / 'hugo.lua'}",
                "-o", str(workdir / "body.typ"),
            ],
            verbose,
            "pandoc",
        )
        body_typ = workdir / "body.typ"
        body_typ.write_text(
            '#import "book.typ": part, appendix, appendix-heading-number, callout, taskbox, hrule\n'
            + body_typ.read_text(encoding="utf-8"),
            encoding="utf-8",
        )

        output = output_path.resolve()
        output.parent.mkdir(parents=True, exist_ok=True)
        result = _run(["typst", "compile", "--root", str(workdir), str(workdir / "main.typ"), str(output)], verbose, "typst")
        if result.stderr.strip():
            _print_typst_diagnostics(result.stderr)

        elapsed = time.time() - started
        chapters = sum(1 for _ in book.iter_chapters())
        print(f"{output} ({output.stat().st_size / 1024:.0f} KB, {chapters} chapters, {elapsed:.1f}s)")
        return output
    except BuildError as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Export Hugo book directory to PDF with author avatar colophon.")
    parser.add_argument("book_dir", type=Path, help="Path to Hugo book root")
    parser.add_argument("-o", "--output", type=Path, required=True, help="Output .pdf path")
    parser.add_argument("--offline", action="store_true", default=True)
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args()
    build_pdf(args.book_dir, args.output, offline=args.offline, verbose=args.verbose)


if __name__ == "__main__":
    main()
