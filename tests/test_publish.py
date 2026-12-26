import contextlib
import io
import json
import tempfile
import unittest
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
        self.assertFalse((self.root / "articles/preview.md").exists())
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
