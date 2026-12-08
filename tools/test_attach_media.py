"""Regression checks for attaching media so it plays in a PR page."""

from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills/ship/scripts/attach_media.py"
SPEC = importlib.util.spec_from_file_location("attach_media", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)
UUID = "d71b92e2-6e72-4ccd-b1e4-4b95bf37261f"
URL = f"https://github.com/user-attachments/assets/{UUID}"
RELEASE = "https://github.com/owner/repo/releases/download/untagged-1/demo.mp4"
BLOB = "https://github.com/owner/repo/blob/main/runs/demo.mp4"
RAW = "https://github.com/owner/repo/raw/main/runs/demo.mp4"
BRANCH = "https://github.com/owner/repo/blob/t3/demo/runs/demo.mp4"


class ContentTypeTest(unittest.TestCase):
    def test_suffix_gives_the_type(self):
        self.assertEqual("video/mp4", MODULE.content_type("demo.mp4", None))
        self.assertEqual("image/png", MODULE.content_type("shot.PNG", None))
        self.assertEqual("video/quicktime", MODULE.content_type("demo.mov", None))
        self.assertEqual("image/svg+xml", MODULE.content_type("chart.svg", None))

    def test_explicit_type_wins(self):
        self.assertEqual("video/webm", MODULE.content_type("demo.bin", "video/webm"))

    def test_unknown_suffix_says_to_pass_a_type(self):
        with self.assertRaises(MODULE.Error) as caught:
            MODULE.content_type("demo.bin", None)
        self.assertIn("--type", str(caught.exception))


class SizeTest(unittest.TestCase):
    def test_empty_file_fails(self):
        with self.assertRaises(MODULE.Error):
            MODULE.check_size(0, "demo.mp4", "video/mp4")

    def test_a_video_over_the_hard_limit_fails(self):
        with self.assertRaises(MODULE.Error) as caught:
            MODULE.check_size(MODULE.VIDEO_BYTES + 1, "demo.mp4", "video/mp4")
        self.assertIn("100 MB", str(caught.exception))

    def test_a_video_over_the_known_cap_warns(self):
        warning = MODULE.check_size(MODULE.IMAGE_BYTES + 1, "demo.mp4", "video/mp4")
        self.assertIsNotNone(warning)
        self.assertIn("10 MB", warning)

    def test_an_image_over_the_limit_fails(self):
        with self.assertRaises(MODULE.Error) as caught:
            MODULE.check_size(MODULE.IMAGE_BYTES + 1, "shot.png", "image/png")
        self.assertIn("10 MB", str(caught.exception))

    def test_a_small_file_passes(self):
        self.assertIsNone(MODULE.check_size(1024, "demo.mp4", "video/mp4"))


class UploadUrlTest(unittest.TestCase):
    def test_query_carries_the_name_type_and_repository(self):
        url = MODULE.upload_url(42, "demo.mp4", "video/mp4")
        self.assertIn("name=demo.mp4", url)
        self.assertIn("content_type=video%2Fmp4", url)
        self.assertIn("repository_id=42", url)
        self.assertTrue(
            url.startswith("https://uploads.github.com/user-attachments/assets?")
        )

    def test_a_user_attachments_url_passes(self):
        self.assertEqual(URL, MODULE.validate_url(URL))

    def test_another_url_fails(self):
        with self.assertRaises(MODULE.Error) as caught:
            MODULE.validate_url(BLOB)
        self.assertIn("user attachments", str(caught.exception))

    def test_a_missing_url_fails(self):
        with self.assertRaises(MODULE.Error):
            MODULE.validate_url(None)


class UploadErrorTest(unittest.TestCase):
    def test_a_404_blames_write_access_not_a_missing_repo(self):
        message = str(MODULE.http_error(404, "", "demo.mp4"))
        self.assertIn("write access", message)

    def test_a_401_says_to_log_in(self):
        self.assertIn("gh auth login", str(MODULE.http_error(401, "", "demo.mp4")))

    def test_a_422_keeps_the_server_message(self):
        message = str(MODULE.http_error(422, "content_type is invalid", "demo.mp4"))
        self.assertIn("content_type is invalid", message)

    def test_a_429_says_to_wait(self):
        self.assertIn("rate limited", str(MODULE.http_error(429, "", "demo.mp4")))


class BodyTest(unittest.TestCase):
    def test_the_bare_url_alone_passes(self):
        self.assertEqual([], MODULE.check_body(f"## Demo\n\n{URL}\n"))

    def test_the_upload_output_passes_unchanged(self):
        self.assertEqual([], MODULE.check_body(URL))

    def test_a_video_in_a_sentence_fails(self):
        errors = MODULE.check_body(f"## Demo\n\nHere is the demo {URL} for the flow.\n")
        self.assertEqual(1, len(errors))
        self.assertIn("alone", errors[0])

    def test_a_trailing_period_after_the_url_fails(self):
        errors = MODULE.check_body(f"## Demo\n\n{URL}.\n")
        self.assertEqual(1, len(errors))

    def test_a_markdown_link_fails(self):
        errors = MODULE.check_body(f"## Demo\n\n[demo]({URL})\n")
        self.assertEqual(1, len(errors))

    def test_a_release_asset_fails(self):
        errors = MODULE.check_body(f"## Demo\n\n{RELEASE}\n")
        self.assertEqual(1, len(errors))
        self.assertIn("release asset", errors[0])

    def test_a_blob_url_fails(self):
        self.assertEqual(1, len(MODULE.check_body(f"## Demo\n\n{BLOB}\n")))

    def test_a_raw_url_fails(self):
        self.assertEqual(1, len(MODULE.check_body(f"## Demo\n\n{RAW}\n")))

    def test_a_branch_url_fails(self):
        self.assertEqual(1, len(MODULE.check_body(f"## Demo\n\n{BRANCH}\n")))

    def test_a_video_inside_an_image_embed_fails(self):
        errors = MODULE.check_body(f"## Demo\n\n![demo]({RELEASE})\n")
        self.assertEqual(1, len(errors))

    def test_the_uploaded_video_inside_an_image_embed_fails(self):
        errors = MODULE.check_body(f"## Demo\n\n![demo]({URL})\n")
        self.assertEqual(1, len(errors))
        self.assertIn("--captures", errors[0])

    def test_a_screenshot_embed_passes_with_captures(self):
        body = f"## Coverage\n\n![shot]({URL})\n"
        self.assertEqual([], MODULE.check_body(body, captures=True))

    def test_a_release_embed_fails_even_with_captures(self):
        errors = MODULE.check_body(f"## Demo\n\n![demo]({RELEASE})\n", captures=True)
        self.assertEqual(1, len(errors))

    def test_an_embed_of_a_plain_image_passes(self):
        body = "## Coverage\n\n![shot](https://example.com/shot.png)\n"
        self.assertEqual([], MODULE.check_body(body))

    def test_a_truncated_asset_id_fails(self):
        self.assertEqual(1, len(MODULE.check_body(f"## Demo\n\n{URL[:-4]}\n")))

    def test_an_uppercase_host_fails(self):
        url = URL.replace("github.com", "GITHUB.COM")
        self.assertEqual(1, len(MODULE.check_body(f"## Demo\n\n{url}\n")))

    def test_an_uppercase_id_fails(self):
        url = URL.replace(UUID, UUID.upper())
        self.assertEqual(1, len(MODULE.check_body(f"## Demo\n\n{url}\n")))

    def test_an_http_scheme_fails(self):
        url = URL.replace("https://", "http://")
        self.assertEqual(1, len(MODULE.check_body(f"## Demo\n\n{url}\n")))

    def test_an_autolink_fails(self):
        self.assertEqual(1, len(MODULE.check_body(f"## Demo\n\n<{URL}>\n")))

    def test_a_release_asset_without_a_video_suffix_fails(self):
        url = "https://github.com/owner/repo/releases/download/untagged-1/demo.mkv"
        self.assertEqual(1, len(MODULE.check_body(f"## Demo\n\n{url}\n")))

    def test_a_video_beside_inline_code_fails(self):
        errors = MODULE.check_body(f"## Demo\n\n`Watch` {URL}\n")
        self.assertEqual(1, len(errors))

    def test_a_ci_artifact_link_fails(self):
        artifact = "https://github.com/owner/repo/actions/runs/123/artifacts/456"
        self.assertEqual(1, len(MODULE.check_body(f"## Demo\n\n[Watch the demo]({artifact})\n")))
        self.assertEqual(1, len(MODULE.check_body(f"## Demo\n\n{artifact}\n")))

    def test_a_url_in_an_indented_code_block_passes(self):
        self.assertEqual([], MODULE.check_body(f"## Demo\n\n    {RELEASE}\n"))
        self.assertEqual([], MODULE.check_body(f"## Demo\n\n\t{RELEASE}\n"))

    def test_a_url_in_a_tilde_fence_passes(self):
        self.assertEqual([], MODULE.check_body(f"## Demo\n\n~~~\n{RELEASE}\n~~~\n"))

    def test_a_video_tag_fails(self):
        errors = MODULE.check_body(f'## Demo\n\n<video src="{URL}"></video>\n')
        self.assertEqual(1, len(errors))

    def test_a_url_in_inline_code_passes(self):
        self.assertEqual([], MODULE.check_body(f"## Demo\n\n`{URL}`\n"))

    def test_a_video_tag_in_inline_code_passes(self):
        self.assertEqual([], MODULE.check_body("## Demo\n\nThe body needs no `<video>` tag.\n"))

    def test_a_url_in_a_fenced_block_passes(self):
        self.assertEqual([], MODULE.check_body(f"## Demo\n\n```\n{RELEASE}\n```\n"))

    def test_a_fenced_block_keeps_the_line_number_of_what_follows(self):
        errors = MODULE.check_body(f"## Demo\n\n```\nno media\n```\n\n{RELEASE}\n")
        self.assertIn("line 7", errors[0])

    def test_two_videos_in_one_paragraph_fail(self):
        errors = MODULE.check_body(f"## Demo\n\n{URL}\n{URL}\n")
        self.assertEqual(1, len(errors))

    def test_a_body_without_a_video_passes(self):
        self.assertEqual([], MODULE.check_body("## Demo\n\nNo video this time.\n"))

    def test_a_file_path_in_prose_is_not_a_video_url(self):
        self.assertEqual([], MODULE.check_body("## Proof\n\n`runs/demo.mp4` replays it.\n"))

    def test_the_line_number_points_at_the_paragraph(self):
        errors = MODULE.check_body(f"# Title\n\n## Demo\n\n{RELEASE}\n")
        self.assertIn("line 5", errors[0])

    def test_a_spaced_blank_line_keeps_the_line_number(self):
        errors = MODULE.check_body(f"# Title\n\n\n## Demo\n \n{RELEASE}\n")
        self.assertIn("line 6", errors[0])


class MainTest(unittest.TestCase):
    def test_an_accepting_body_exits_zero(self):
        with tempfile.TemporaryDirectory() as folder:
            body = Path(folder) / "body.md"
            body.write_text(f"## Demo\n\n{URL}\n", encoding="utf-8")
            self.assertEqual(0, MODULE.main(["--check-body", str(body)]))

    def test_a_rejecting_body_exits_one(self):
        with tempfile.TemporaryDirectory() as folder:
            body = Path(folder) / "body.md"
            body.write_text(f"## Demo\n\n{RELEASE}\n", encoding="utf-8")
            self.assertEqual(1, MODULE.main(["--check-body", str(body)]))

    def test_captures_flag_accepts_a_screenshot_embed(self):
        with tempfile.TemporaryDirectory() as folder:
            body = Path(folder) / "body.md"
            body.write_text(f"## Coverage\n\n![shot]({URL})\n", encoding="utf-8")
            self.assertEqual(1, MODULE.main(["--check-body", str(body)]))
            self.assertEqual(0, MODULE.main(["--check-body", str(body), "--captures"]))

    def test_a_missing_body_says_what_to_do(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(1, MODULE.main(["--check-body", str(Path(folder) / "gone.md")]))


if __name__ == "__main__":
    unittest.main()
