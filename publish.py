#!/usr/bin/env python3
"""Prepare a Notion Markdown export for the site's article system."""

import argparse
from datetime import date, datetime, timedelta, timezone
from email.utils import format_datetime
import json
import re
import shlex
import shutil
import stat
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from urllib.parse import quote, unquote, urlsplit


ROOT = Path(__file__).resolve().parent
SITE_URL = "https://kijoe20.github.io"
IMAGE_WARNING_THRESHOLD = 1_000_000
IMAGE_LINK = re.compile(r"(!\[[^\]]*\]\()(<[^>]+>|[^)\s]+)(\))")
SAFE_NAME = re.compile(r"[^a-z0-9]+")


@dataclass
class PublishResult:
    slug: str
    title: str
    publish_date: str
    image_count: int
    files_changed: list[str]
    git_paths: list[str]


def slugify(value: str) -> str:
    value = value.lower().replace(" ", "-")
    value = re.sub(r"[^a-z0-9-]", "", value)
    return re.sub(r"-+", "-", value).strip("-")


def clean_body(value: str) -> str:
    lines = value.splitlines()
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()

    cleaned = []
    blank_count = 0
    for line in lines:
        if line.strip():
            cleaned.append(line)
            blank_count = 0
        elif blank_count == 0:
            cleaned.append("")
            blank_count = 1
    return "\n".join(cleaned)


def extract_title_and_body(markdown: str, filename: str) -> tuple[str, str]:
    lines = markdown.splitlines()
    title = Path(filename).stem
    for index, line in enumerate(lines):
        if not line.strip():
            continue
        match = re.match(r"^\s*#\s+(.+?)\s*#*\s*$", line)
        if match:
            title = match.group(1).strip()
            del lines[index]
        break
    return title, clean_body("\n".join(lines))


def first_paragraph(body: str) -> str:
    for paragraph in re.split(r"\n\s*\n", body):
        paragraph = paragraph.strip()
        if paragraph and not re.fullmatch(r"#{1,6}\s+.*", paragraph):
            return paragraph
    return ""


def make_excerpt(body: str) -> str:
    excerpt = first_paragraph(body)
    if len(excerpt) > 120:
        return excerpt[:117].rstrip() + "..."
    return excerpt


def is_chinese_dominant(title: str) -> bool:
    chinese_count = sum(
        "\u3400" <= character <= "\u9fff" for character in title
    )
    latin_count = sum(character.isascii() and character.isalnum() for character in title)
    return chinese_count > latin_count


def validate_date(value: str) -> str:
    try:
        parsed = date.fromisoformat(value)
    except ValueError as error:
        raise ValueError("date must be a valid date in YYYY-MM-DD format") from error
    if parsed.isoformat() != value:
        raise ValueError("date must be in YYYY-MM-DD format")
    return value


def safe_extract_zip(archive: zipfile.ZipFile, destination: Path) -> None:
    for member in archive.infolist():
        name = member.filename.replace("\\", "/")
        relative = PurePosixPath(name)
        mode = member.external_attr >> 16
        if relative.is_absolute() or ".." in relative.parts or re.match(r"^[a-zA-Z]:", name):
            raise ValueError(f"unsafe path in zip archive: {member.filename}")
        if member.is_dir() or stat.S_ISLNK(mode):
            continue

        target = destination.joinpath(*relative.parts)
        if not target.resolve().is_relative_to(destination.resolve()):
            raise ValueError(f"unsafe path in zip archive: {member.filename}")
        target.parent.mkdir(parents=True, exist_ok=True)
        with archive.open(member) as source, target.open("wb") as output:
            shutil.copyfileobj(source, output)


def clean_image_name(source: Path) -> str:
    stem = SAFE_NAME.sub("-", source.stem.lower()).strip("-") or "image"
    suffix = source.suffix.lower()
    suffix = "." + re.sub(r"[^a-z0-9]", "", suffix[1:]) if suffix else ""
    return stem + suffix


def image_source(url: str, markdown_dir: Path, source_root: Path) -> Path | None:
    if url.startswith("<") and url.endswith(">"):
        url = url[1:-1]
    parsed = urlsplit(url)
    if parsed.scheme or parsed.netloc or not parsed.path or parsed.path.startswith("/"):
        return None
    candidate = (markdown_dir / unquote(parsed.path)).resolve()
    try:
        candidate.relative_to(source_root.resolve())
    except ValueError:
        return None
    return candidate if candidate.is_file() else None


def replace_images(
    body: str,
    markdown_dir: Path,
    source_root: Path,
    image_dir: Path,
    slug: str,
    force: bool,
) -> tuple[str, list[tuple[Path, Path]]]:
    copies: list[tuple[Path, Path]] = []
    source_targets: dict[Path, Path] = {}
    used_names: set[str] = set()

    def replace(match: re.Match) -> str:
        original = match.group(2)
        url = original[1:-1] if original.startswith("<") and original.endswith(">") else original
        source = image_source(url, markdown_dir, source_root)
        if source is None:
            if not urlsplit(url).scheme:
                print(f"Warning: referenced image not found: {url}", file=sys.stderr)
            return match.group(0)

        if source in source_targets:
            target = source_targets[source]
        else:
            filename = clean_image_name(source)
            stem, suffix = Path(filename).stem, Path(filename).suffix
            target = image_dir / filename
            counter = 2
            while filename in used_names or (
                target.exists() and not force and target.read_bytes() != source.read_bytes()
            ):
                filename = f"{stem}-{counter}{suffix}"
                target = image_dir / filename
                counter += 1
            used_names.add(filename)
            source_targets[source] = target
            copies.append((source, target))
            size = source.stat().st_size
            if size > IMAGE_WARNING_THRESHOLD:
                print(
                    f"Warning: image {source.name} is {size / 1_000_000:.1f} MB "
                    "(>1 MB) — consider compressing before publishing.",
                    file=sys.stderr,
                )
        return f"{match.group(1)}images/{slug}/{target.name}{match.group(3)}"

    return IMAGE_LINK.sub(replace, body), copies


def write_if_changed(path: Path, content: bytes, dry_run: bool) -> bool:
    if path.exists() and path.read_bytes() == content:
        return False
    if not dry_run:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    return True


def generate_sitemap_and_feed(entries: list[dict]) -> tuple[bytes, bytes]:
    sitemap_namespace = "http://www.sitemaps.org/schemas/sitemap/0.9"
    ET.register_namespace("", sitemap_namespace)
    sitemap = ET.Element(f"{{{sitemap_namespace}}}urlset")

    def add_sitemap_url(location: str, last_modified: str | None = None) -> None:
        url = ET.SubElement(sitemap, f"{{{sitemap_namespace}}}url")
        ET.SubElement(url, f"{{{sitemap_namespace}}}loc").text = location
        if last_modified is not None:
            ET.SubElement(url, f"{{{sitemap_namespace}}}lastmod").text = last_modified

    add_sitemap_url(f"{SITE_URL}/")
    add_sitemap_url(f"{SITE_URL}/articles.html")

    rss = ET.Element("rss", {"version": "2.0"})
    channel = ET.SubElement(rss, "channel")
    ET.SubElement(channel, "title").text = "KiToolkit"
    ET.SubElement(channel, "link").text = f"{SITE_URL}/"
    ET.SubElement(channel, "description").text = (
        "Things Ki finds useful or interesting enough to preserve."
    )

    for entry in sorted(entries, key=lambda item: item["date"], reverse=True):
        article_url = (
            f"{SITE_URL}/article.html?article={quote(entry['filename'], safe='-._~')}"
        )
        add_sitemap_url(article_url, date.fromisoformat(entry["date"]).isoformat())

        item = ET.SubElement(channel, "item")
        ET.SubElement(item, "title").text = entry["title"]
        ET.SubElement(item, "link").text = article_url
        ET.SubElement(item, "description").text = entry["excerpt"]
        published = datetime.strptime(entry["date"], "%Y-%m-%d").replace(
            tzinfo=timezone(timedelta(hours=8))
        )
        ET.SubElement(item, "pubDate").text = format_datetime(published)

    ET.indent(sitemap, space="  ")
    ET.indent(rss, space="  ")
    return (
        ET.tostring(sitemap, encoding="utf-8", xml_declaration=True) + b"\n",
        ET.tostring(rss, encoding="utf-8", xml_declaration=True) + b"\n",
    )


def publish(
    input_path: Path,
    *,
    slug: str | None = None,
    article_date: str | None = None,
    excerpt: str | None = None,
    dry_run: bool = False,
    force: bool = False,
    repo_root: Path = ROOT,
) -> PublishResult:
    input_path = input_path.resolve()
    if not input_path.is_file():
        raise ValueError(f"input file does not exist: {input_path}")

    temporary_directory = None
    try:
        if input_path.suffix.lower() == ".zip":
            temporary_directory = tempfile.TemporaryDirectory(prefix="publish-")
            source_root = Path(temporary_directory.name)
            with zipfile.ZipFile(input_path) as archive:
                safe_extract_zip(archive, source_root)
            markdown_files = sorted(source_root.rglob("*.md"))
            if len(markdown_files) != 1:
                raise ValueError(
                    f"zip must contain exactly one Markdown file; found {len(markdown_files)}"
                )
            markdown_path = markdown_files[0]
        elif input_path.suffix.lower() == ".md":
            markdown_path = input_path
            source_root = input_path.parent
        else:
            raise ValueError("input must be a .md file or .zip archive")

        try:
            markdown = markdown_path.read_text(encoding="utf-8")
        except UnicodeDecodeError as error:
            raise ValueError(f"Markdown file is not valid UTF-8: {markdown_path}") from error

        title, body = extract_title_and_body(markdown, markdown_path.name)
        generated_slug = slugify(title)
        if slug is not None:
            slug = slugify(slug)
            if not slug:
                raise ValueError("--slug must contain at least one ASCII letter or number")
        elif not generated_slug or (
            len(generated_slug) < 3 and is_chinese_dominant(title)
        ):
            raise ValueError(
                "Could not generate a useful slug from this title; provide one with --slug."
            )
        else:
            slug = generated_slug

        article_date = validate_date(article_date or date.today().isoformat())
        excerpt = excerpt if excerpt is not None else make_excerpt(body)

        articles_dir = repo_root / "articles"
        article_path = articles_dir / f"{slug}.md"
        index_path = articles_dir / "articles.json"
        if article_path.exists() and not force:
            raise FileExistsError(
                f"article already exists: {article_path}; pass --force to overwrite it"
            )

        body, image_copies = replace_images(
            body, markdown_path.parent, source_root, articles_dir / "images" / slug, slug, force
        )
        frontmatter = (
            "---\n"
            f"title: {json.dumps(title, ensure_ascii=False)}\n"
            f"date: {json.dumps(article_date)}\n"
            'author: "Kijoe"\n'
            f"excerpt: {json.dumps(excerpt, ensure_ascii=False)}\n"
            "---\n"
        )
        article_content = (frontmatter + "\n" + body + "\n").encode("utf-8")

        if index_path.exists():
            entries = json.loads(index_path.read_text(encoding="utf-8"))
            if not isinstance(entries, list):
                raise ValueError("articles/articles.json must contain a JSON array")
        else:
            entries = []
        entries = [entry for entry in entries if entry.get("filename") != slug]
        entries.append(
            {"filename": slug, "title": title, "date": article_date, "excerpt": excerpt}
        )
        entries.sort(key=lambda entry: entry.get("date", ""), reverse=True)
        index_content = (json.dumps(entries, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
        sitemap_content, feed_content = generate_sitemap_and_feed(entries)
        sitemap_path = repo_root / "sitemap.xml"
        feed_path = repo_root / "feed.xml"

        changed: list[str] = []
        git_paths = [article_path.relative_to(repo_root).as_posix()]
        for source, target in image_copies:
            if write_if_changed(target, source.read_bytes(), dry_run):
                changed.append(target.relative_to(repo_root).as_posix())
            git_paths.append(target.relative_to(repo_root).as_posix())
        if write_if_changed(article_path, article_content, dry_run):
            changed.append(article_path.relative_to(repo_root).as_posix())
        if write_if_changed(index_path, index_content, dry_run):
            changed.append(index_path.relative_to(repo_root).as_posix())
        git_paths.append(index_path.relative_to(repo_root).as_posix())
        if write_if_changed(sitemap_path, sitemap_content, dry_run):
            changed.append(sitemap_path.relative_to(repo_root).as_posix())
        if write_if_changed(feed_path, feed_content, dry_run):
            changed.append(feed_path.relative_to(repo_root).as_posix())
        git_paths.extend(
            [
                sitemap_path.relative_to(repo_root).as_posix(),
                feed_path.relative_to(repo_root).as_posix(),
            ]
        )

        result = PublishResult(slug, title, article_date, len(image_copies), changed, git_paths)
        print(f"Slug: {result.slug}")
        print(f"Title: {result.title}")
        print(f"Date: {result.publish_date}")
        print(f"Images copied: {result.image_count}")
        print("Files changed:")
        for path in result.files_changed:
            print(f"  {path}")
        if not result.files_changed:
            print("  (none)")
        print("Next commands:")
        print(f"  git add {' '.join(shlex.quote(path) for path in result.git_paths)}")
        print(f"  git commit -m {shlex.quote(f'Add article: {title}')}")
        print("  git push")
        return result
    finally:
        if temporary_directory is not None:
            temporary_directory.cleanup()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Notion-exported Markdown or ZIP file")
    parser.add_argument("--slug", help="article slug (useful for titles without Latin characters)")
    parser.add_argument("--date", dest="article_date", help="publication date (YYYY-MM-DD)")
    parser.add_argument("--excerpt", help="article summary")
    parser.add_argument("--dry-run", action="store_true", help="show changes without writing files")
    parser.add_argument("--force", action="store_true", help="overwrite an existing article")
    args = parser.parse_args(argv)
    try:
        publish(
            args.input,
            slug=args.slug,
            article_date=args.article_date,
            excerpt=args.excerpt,
            dry_run=args.dry_run,
            force=args.force,
        )
    except (OSError, ValueError, zipfile.BadZipFile, json.JSONDecodeError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
