import contextlib
import io
import json
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from publish import publish


class PublishTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary_directory.name)
        (self.root / "articles").mkdir()
        (self.root / "articles" / "articles.json").write_text(
            json.dumps(
                [
                    {
                        "filename": "older",
                        "title": "Older",
                        "date": "2020-01-01",
                        "excerpt": "Old",
                    }
                ]
            ),
            encoding="utf-8",
        )
        self.inbox = self.root / "inbox"
        self.inbox.mkdir()

    def tearDown(self):
        self.temporary_directory.cleanup()

    def run_publish(self, path, **options):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            result = publish(path, repo_root=self.root, **options)
        return result, output.getvalue()

    def test_markdown_frontmatter_images_and_index(self):
        image_dir = self.inbox / "My Folder"
        image_dir.mkdir()
        (image_dir / "My Photo.PNG").write_bytes(b"image")
        markdown = self.inbox / "my-page.md"
        markdown.write_text(
            "# A New Article\n\nFirst paragraph here.\n\n\n\n"
            "![alt](My%20Folder/My%20Photo.PNG)\n",
            encoding="utf-8",
        )

        result, output = self.run_publish(
            markdown, article_date="2025-06-07", excerpt='A "quoted" excerpt'
        )

        article = (self.root / "articles" / "a-new-article.md").read_text(encoding="utf-8")
        self.assertIn('title: "A New Article"', article)
        self.assertIn('date: "2025-06-07"', article)
        self.assertIn('excerpt: "A \\"quoted\\" excerpt"', article)
        self.assertNotIn("# A New Article", article)
        self.assertIn("![alt](images/a-new-article/my-photo.png)", article)
        self.assertIn("First paragraph here.\n\n![alt]", article)
        self.assertEqual(
            (self.root / "articles/images/a-new-article/my-photo.png").read_bytes(), b"image"
        )
        entries = json.loads((self.root / "articles/articles.json").read_text(encoding="utf-8"))
        self.assertEqual(entries[0]["filename"], "a-new-article")
        self.assertEqual(entries[0]["excerpt"], 'A "quoted" excerpt')
        self.assertEqual(result.image_count, 1)
        self.assertIn("git commit -m 'Add article: A New Article'", output)
        self.assertTrue(output.rstrip().endswith("git push"))

    def test_sitemap_and_feed_are_generated_with_escaped_article_data(self):
        source = self.inbox / "escaped.md"
        source.write_text(
            "# Research & Development\n\nText about tools & ideas.",
            encoding="utf-8",
        )

        result, output = self.run_publish(source, article_date="2025-06-07")

        sitemap_bytes = (self.root / "sitemap.xml").read_bytes()
        sitemap = ET.fromstring(sitemap_bytes)
        sitemap_namespace = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
        sitemap_urls = sitemap.findall("s:url", sitemap_namespace)
        locations = [url.findtext("s:loc", namespaces=sitemap_namespace) for url in sitemap_urls]
        article_url = "https://kijoe20.github.io/article.html?article=research-development"
        self.assertIn("https://kijoe20.github.io/", locations)
        self.assertIn("https://kijoe20.github.io/articles.html", locations)
        article_sitemap_url = next(url for url in sitemap_urls if url.findtext(
            "s:loc", namespaces=sitemap_namespace
        ) == article_url)
        self.assertEqual(
            article_sitemap_url.findtext("s:lastmod", namespaces=sitemap_namespace),
            "2025-06-07",
        )

        feed_bytes = (self.root / "feed.xml").read_bytes()
        feed = ET.fromstring(feed_bytes)
        channel = feed.find("channel")
        self.assertEqual(channel.findtext("title"), "KiToolkit")
        self.assertEqual(channel.findtext("link"), "https://kijoe20.github.io/")
        self.assertEqual(
            channel.findtext("description"),
            "Things Ki finds useful or interesting enough to preserve.",
        )
        items = channel.findall("item")
        self.assertEqual(
            [item.findtext("title") for item in items],
            ["Research & Development", "Older"],
        )
        item = next(
            item for item in items if item.findtext("title") == "Research & Development"
        )
        self.assertEqual(item.findtext("link"), article_url)
        self.assertEqual(item.findtext("pubDate"), "Sat, 07 Jun 2025 00:00:00 +0800")
        self.assertEqual(item.findtext("description"), "Text about tools & ideas.")
        self.assertIn(b"Research &amp; Development", feed_bytes)
        self.assertIn(b"tools &amp; ideas.", feed_bytes)
        self.assertIn("sitemap.xml", result.files_changed)
        self.assertIn("feed.xml", result.files_changed)
        self.assertIn("git add", output)
        self.assertIn("sitemap.xml", output)
        self.assertIn("feed.xml", output)

    def test_large_images_warn_and_small_images_do_not(self):
        (self.inbox / "small.png").write_bytes(b"small")
        (self.inbox / "large.png").write_bytes(b"x" * 1_500_001)
        source = self.inbox / "images.md"
        source.write_text(
            "# Image Sizes\n\n![small](small.png)\n\n![large](large.png)",
            encoding="utf-8",
        )
        warnings = io.StringIO()

        with contextlib.redirect_stderr(warnings):
            self.run_publish(source, dry_run=True)

        self.assertIn("Warning: image large.png is 1.5 MB (>1 MB)", warnings.getvalue())
        self.assertNotIn("small.png", warnings.getvalue())

    def test_inbox_exports_are_ignored_but_placeholder_is_not(self):
        repository_root = Path(__file__).resolve().parents[1]
        ignore_rules = (repository_root / ".gitignore").read_text(encoding="utf-8")
        self.assertIn("inbox/*\n!inbox/.gitkeep", ignore_rules)
        self.assertTrue((repository_root / "inbox" / ".gitkeep").is_file())

    def test_zip_input_and_chinese_title_requires_slug(self):
        archive_path = self.inbox / "notion.zip"
        with zipfile.ZipFile(archive_path, "w") as archive:
            archive.writestr("Export/page.md", "# 你好世界\n\nHello there.")
            archive.writestr("Export/picture.png", b"picture")
        with self.assertRaisesRegex(ValueError, "provide one with --slug"):
            self.run_publish(archive_path)

        result, _ = self.run_publish(archive_path, slug="hello-world")
        self.assertEqual(result.slug, "hello-world")
        self.assertTrue((self.root / "articles/hello-world.md").exists())

    def test_existing_article_requires_force(self):
        source = self.inbox / "article.md"
        source.write_text("# Existing Title\n\nNew text.", encoding="utf-8")
        existing = self.root / "articles/existing-title.md"
        existing.write_text("keep me", encoding="utf-8")
        with self.assertRaisesRegex(FileExistsError, "--force"):
            self.run_publish(source)

        self.run_publish(source, force=True)
        self.assertIn("New text.", existing.read_text(encoding="utf-8"))

    def test_dry_run_does_not_write_and_missing_image_warns(self):
        source = self.inbox / "preview.md"
        source.write_text(
            "# Preview\n\nText.\n\n![missing](not-there.png)", encoding="utf-8"
        )
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            result, _ = self.run_publish(source, dry_run=True)

        self.assertIn("not found", stderr.getvalue())
        self.assertIn("articles/preview.md", result.files_changed)
        self.assertIn("sitemap.xml", result.files_changed)
        self.assertIn("feed.xml", result.files_changed)
        self.assertFalse((self.root / "articles/preview.md").exists())
        self.assertFalse((self.root / "sitemap.xml").exists())
        self.assertFalse((self.root / "feed.xml").exists())
        self.assertEqual(
            json.loads((self.root / "articles/articles.json").read_text(encoding="utf-8"))[0][
                "filename"
            ],
            "older",
        )

    def test_zip_path_traversal_is_rejected(self):
        archive_path = self.inbox / "unsafe.zip"
        with zipfile.ZipFile(archive_path, "w") as archive:
            archive.writestr("../outside.md", "# Unsafe")
        with self.assertRaisesRegex(ValueError, "unsafe path"):
            self.run_publish(archive_path)


if __name__ == "__main__":
    unittest.main()
