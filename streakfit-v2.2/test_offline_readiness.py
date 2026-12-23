import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import verify_offline_readiness as offline


class OfflineReadinessTests(unittest.TestCase):
    def test_public(self):
        self.assertGreater(offline.scan_public(offline.ROOT / "public"), 0)

    def test_display_comments_and_local_assets(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "page.html").write_text("""
                <!-- <script src="//cdn.invalid"></script> -->
                <span>https://example.org</span><a href="//example.org">URL</a>
                <script src="/local.js"></script><img src="data:image/png;base64,AA">
                <script>const label = 'https://example.org'</script>
            """)
            (root / "style.css").write_text("""
                /* @import "//cdn.invalid"; */
                a {background:url(./icon.svg);content:"url(https://example.org)"}
            """)
            self.assertEqual(offline.scan_public(root), 2)

    def test_remote_assets_rejected(self):
        cases = [
            '<SCRIPT SRC="HTTPS://cdn.invalid/app.js"></SCRIPT>',
            '<link href="//cdn.invalid/font.css">',
            '<img src=http://cdn.invalid/logo>',
            '<img srcset="local 1x, //cdn.invalid/logo 2x">',
            '<style>a{background:url(//cdn.invalid/logo)}</style>',
            '<p style="background: url(https://cdn.invalid/logo)">',
            '@import "https://cdn.invalid/theme";',
            "a {background: URL( '//cdn.invalid/logo' )}",
        ]
        for source in cases:
            with self.subTest(source=source), TemporaryDirectory() as tmp:
                path = Path(tmp) / ("page.html" if source.startswith("<") else "theme.css")
                path.write_text(source)
                with self.assertRaisesRegex(RuntimeError, "cdn.invalid"):
                    offline.scan_public(Path(tmp))

    def test_local_workout(self):
        with patch.dict(os.environ, STREAKFIT_DB_PATH=":memory:"):
            offline.check_api()
            self.assertEqual(os.environ["STREAKFIT_DB_PATH"], ":memory:")

    def test_report_failure_replaces_previous_pass(self):
        with TemporaryDirectory() as tmp, patch.object(offline, "REPORT", Path(tmp) / "report.md"):
            offline.REPORT.write_text("PASS")
            with patch.object(offline, "scan_public", side_effect=RuntimeError("remote asset")):
                with self.assertRaisesRegex(RuntimeError, "remote asset"):
                    offline.main()
            self.assertIn("FAIL", offline.REPORT.read_text(encoding="utf8"))


if __name__ == "__main__":
    unittest.main()
