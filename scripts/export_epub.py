#!/usr/bin/env python3
"""Export Hugo book directory to EPUB3 by reusing pdf-book-exporter's parser & preprocessor."""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from pdf_book_exporter.assets import Assets
from pdf_book_exporter.book import Book, Chapter, Part, load_book
from pdf_book_exporter.markdown import preprocess

PANDOC_FORMAT = "commonmark_x+implicit_figures-gfm_auto_identifiers"


def _chapter_markdown(chapter: Chapter, level: int, assets: Assets, lang: str) -> str:
    body = preprocess(
        chapter.body,
        chapter_dir=chapter.directory,
        title_level=level,
        lang=lang,
        resolve_image=assets.resolver(chapter.directory),
    )
    parts = [f"{'#' * level} {chapter.title}\n\n{body}"]
    for child in chapter.children:
        parts.append(_chapter_markdown(child, level + 1, assets, lang))
    return "\n\n".join(parts)


def _part_markdown(part: Part, assets: Assets, lang: str) -> str:
    intro = ""
    if part.intro.strip() and part.directory is not None:
        intro = preprocess(
            part.intro,
            chapter_dir=part.directory,
            title_level=1,
            lang=lang,
            resolve_image=assets.resolver(part.directory),
        ).strip()
    block = f"# {part.title} {{.part-heading .unnumbered}}\n\n"
    if intro:
        block += intro + "\n\n"
    return block


def render_epub_markdown(book: Book, assets: Assets) -> str:
    lang = book.config.language
    chunks: list[str] = []
    for chapter in book.loose_chapters:
        chunks.append(_chapter_markdown(chapter, 1, assets, lang))
    for part in book.parts:
        chunks.append(_part_markdown(part, assets, lang))
        for chapter in part.chapters:
            # Chapters sit under parts at H1 so EPUB splits cleanly by chapter and TOC depth 2 includes services
            chunks.append(_chapter_markdown(chapter, 1, assets, lang))
    return "\n\n".join(chunks) + "\n"


def build_epub(book_dir: Path, output_path: Path, keep: bool = False) -> Path:
    book_dir = book_dir.resolve()
    output_path = output_path.resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    scripts_dir = book_dir / "scripts"

    book = load_book(book_dir, include_drafts=False)
    workdir = Path(tempfile.mkdtemp(prefix="aws-cookbook-epub-"))
    try:
        assets = Assets(book_dir, workdir, offline=True)
        body_md = render_epub_markdown(book, assets)
        body_path = workdir / "body.md"
        body_path.write_text(body_md, encoding="utf-8")

        cover_arg: list[str] = []
        if book.config.cover:
            staged_cover = assets.add_source(book.config.cover, prefix="cover-")
            if staged_cover:
                cover_arg = [f"--epub-cover-image={workdir / staged_cover}"]

        lang_tag = "zh-Hans" if book.config.language.startswith("zh") else book.config.language
        cmd = [
            "pandoc",
            str(body_path),
            "-f",
            PANDOC_FORMAT,
            "-t",
            "epub3",
            "--lua-filter",
            str(scripts_dir / "epub.lua"),
            "--css",
            str(scripts_dir / "epub.css"),
            "--resource-path",
            str(workdir),
            "--toc",
            "--toc-depth",
            str(book.config.toc_depth),
            "--split-level=1",
            "--metadata",
            f"title={book.config.title}",
            "--metadata",
            f"subtitle={book.config.subtitle}",
            "--metadata",
            f"author={book.config.author}",
            "--metadata",
            f"publisher={book.config.publisher}",
            "--metadata",
            f"description={book.config.description}",
            "--metadata",
            f"date={book.config.date}",
            "--metadata",
            f"lang={lang_tag}",
            "--metadata",
            "toc-title=目录",
            *cover_arg,
            "-o",
            str(output_path),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0:
            raise RuntimeError(f"pandoc epub3 failed:\n{res.stderr}")
        if res.stderr.strip():
            print(res.stderr.strip(), file=sys.stderr)
        if assets.warnings:
            print(f"EPUB asset warnings: {len(assets.warnings)}", file=sys.stderr)
        print(f"Built EPUB: {output_path} ({output_path.stat().st_size:,} bytes)")
        return output_path
    finally:
        if not keep:
            shutil.rmtree(workdir, ignore_errors=True)
        else:
            print(f"Kept workdir: {workdir}", file=sys.stderr)


def main() -> None:
    parser = argparse.ArgumentParser(description="Export Hugo book directory to EPUB3.")
    parser.add_argument("book_dir", type=Path, help="Path to Hugo book root")
    parser.add_argument("-o", "--output", type=Path, required=True, help="Output .epub path")
    parser.add_argument("--keep", action="store_true", help="Keep intermediate workdir")
    args = parser.parse_args()
    build_epub(args.book_dir, args.output, keep=args.keep)


if __name__ == "__main__":
    main()
