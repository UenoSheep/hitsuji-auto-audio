"""Unit tests for addon.engines.edge_drm."""

import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from addon.engines.edge_drm import DRM, generate_sec_ms_gec_v2

TOKEN_V2_RE = re.compile(r"^[0-9A-F]{16}-[0-9A-F]{64}$")


class TestEdgeDRM(unittest.TestCase):
    def setUp(self) -> None:
        DRM.clock_skew_seconds = 0.0

    def test_token_format_and_determinism(self) -> None:
        t1 = generate_sec_ms_gec_v2(1700000000.0)
        t2 = generate_sec_ms_gec_v2(1700000000.0)
        t3 = generate_sec_ms_gec_v2(1700000060.0)  # same 5-min window
        t4 = generate_sec_ms_gec_v2(1700000400.0)  # next 5-min window
        self.assertRegex(t1, TOKEN_V2_RE)
        self.assertEqual(t1, t2)
        self.assertEqual(t1, t3)
        self.assertNotEqual(t1, t4)

    def test_clock_skew_adjustment_from_date_header(self) -> None:
        ok = DRM.adjust_clock_skew_from_date_header("Wed, 21 Oct 2015 07:28:00 GMT")
        self.assertTrue(ok)
        adjusted = DRM.get_unix_timestamp()
        # Should now be within a few seconds of 2015-10-21T07:28:00Z (1445412480)
        self.assertAlmostEqual(adjusted, 1445412480.0, delta=5.0)

    def test_invalid_date_header_returns_false(self) -> None:
        self.assertFalse(DRM.adjust_clock_skew_from_date_header(None))
        self.assertFalse(DRM.adjust_clock_skew_from_date_header("not-a-date"))

    def test_headers_with_muid(self) -> None:
        hdrs = DRM.headers_with_muid({"User-Agent": "Test"})
        self.assertIn("Cookie", hdrs)
        self.assertRegex(hdrs["Cookie"], r"^muid=[0-9A-F]{32};$")


if __name__ == "__main__":
    unittest.main()
