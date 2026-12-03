"""Validações offline da versão acadêmica de apresentação."""
import sqlite3
import sys
import unittest
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from presentation_preflight import inspect_demo_snapshot, PresentationNotReady


def sample(*, role="admin", active=1):
    conn = sqlite3.connect(":memory:")
    conn.executescript((ROOT / "schema.sql").read_text(encoding="utf-8"))
    conn.execute(
        "INSERT INTO users(name,email,password_hash,role,active) VALUES(?,?,?,?,?)",
        ("Admin Exemplo", "admin@ctpulse.com", "hash-de-teste-nao-usado", role, active)
    )
    dump = "\n".join(conn.iterdump()).encode("utf-8")
    conn.close()
    return zlib.compress(dump)


class PresentationChecks(unittest.TestCase):
    def test_active_admin_and_collections(self):
        counts = inspect_demo_snapshot(sample())
        self.assertEqual(counts["users"], 1)
        self.assertEqual(counts["classes"], 0)
        self.assertIn("payments", counts)

    def test_rejects_missing_or_inactive_admin(self):
        for blob in (sample(role="student"), sample(active=0)):
            with self.subTest(blob=blob[:12]):
                with self.assertRaises(PresentationNotReady):
                    inspect_demo_snapshot(blob)

    def test_rejects_invalid_blob(self):
        with self.assertRaises((ValueError, zlib.error)):
            inspect_demo_snapshot(b"not-a-compressed-snapshot")

    def test_presentation_script_does_not_seed_new_database(self):
        script = (ROOT / "start-presentation.sh").read_text(encoding="utf-8")
        self.assertIn("export CT_FIRESTORE_DEMO_SEED=0", script)
        self.assertIn("python presentation_preflight.py", script)
        self.assertIn("export CT_PERSISTENCE=firestore", script)
        self.assertIn('CT_ALLOW_SIGNUP="${CT_ALLOW_SIGNUP:-0}"', script)
        self.assertNotIn("python server.py demo", script)


if __name__ == "__main__":
    unittest.main()
