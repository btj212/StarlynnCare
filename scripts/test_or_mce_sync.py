"""
Why this exists:
Oregon's memory care label froze at the May 2026 import, and 117 endorsed
homes showed a false "Unendorsed Memory Care — ORS 443.886(6)" warning. The
weekly sync now re-reads the state's endorsement roster. A bad or short export
must never be read as the roster, because the sync would then label the wrong
homes. These checks fail if the roster reader accepts such a file.

Fixture: the state's Memory Care roster exported 2026-12-15 (ID, Type,
Memory Care, Status only).

Run: python3 scripts/test_or_mce_sync.py
"""
import csv
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scrapers"))
sys.path.insert(0, str(ROOT / "scripts"))

import or_mce_sync  # noqa: E402

FIXTURE = ROOT / "scripts" / "fixtures" / "or_mce_roster_2026-12-15.csv"


def write(rows, header=("ID", "Type", "Memory Care", "Status")) -> Path:
    fh = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, newline="")
    w = csv.writer(fh)
    w.writerow(header)
    w.writerows(rows)
    fh.close()
    return Path(fh.name)


class RosterReader(unittest.TestCase):
    def test_real_roster_is_read(self):
        ids = or_mce_sync.read_roster(FIXTURE)
        self.assertEqual(len(ids), 262)
        self.assertIn("50R498", ids)  # Awbrey Place, Bend: endorsed, was flagged unendorsed

    def test_a_row_that_is_not_memory_care_rejects_the_file(self):
        rows = [[f"50R{i:03d}", "RCF", "Yes", "Open"] for i in range(200)]
        rows.append(["50R999", "RCF", "No", "Open"])
        with self.assertRaises(ValueError):
            or_mce_sync.read_roster(write(rows))

    def test_a_short_export_is_rejected(self):
        rows = [[f"50R{i:03d}", "RCF", "Yes", "Open"] for i in range(20)]
        with self.assertRaises(ValueError):
            or_mce_sync.read_roster(write(rows))

    def test_missing_columns_reject_the_file(self):
        rows = [[f"50R{i:03d}", "RCF", "Open"] for i in range(200)]
        with self.assertRaises(ValueError):
            or_mce_sync.read_roster(write(rows, header=("ID", "Type", "Status")))

    def test_missing_file_is_rejected(self):
        with self.assertRaises(ValueError):
            or_mce_sync.read_roster(Path("/nonexistent/providers.csv"))

    def test_weekly_runs_sync_before_recompute(self):
        src = (ROOT / "scripts" / "weekly_inspection_ingest.py").read_text()
        body = src[src.index("def ingest_or(") : src.index("def _env_flag_args(")]
        self.assertIn('"--providers"', body)
        self.assertLess(body.index("or_mce_sync.py"), body.index("recompute_publishable.py"))


if __name__ == "__main__":
    unittest.main()
