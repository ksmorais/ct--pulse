"""Testes locais da ferramenta de manutenção demonstrativa."""
import sqlite3
import sys
import unittest
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import admin_demo_recovery as recovery
import server


def sample():
    conn = sqlite3.connect(":memory:")
    conn.executescript((ROOT / "schema.sql").read_text())
    conn.execute("INSERT INTO users(name,email,password_hash,role) VALUES(?,?,?,?)",
                 ("Admin Demo", "admin@ctpulse.com", server.hash_password("SenhaAntigaTeste123!"), "admin"))
    conn.execute("INSERT INTO users(name,email,password_hash,role) VALUES(?,?,?,?)",
                 ("Aluno Demo", "teste@example.test", server.hash_password("SenhaAlunoTeste123!"), "student"))
    conn.commit()
    raw = "\n".join(conn.iterdump()).encode("utf-8")
    conn.close()
    return zlib.compress(raw)


class RecoveryTests(unittest.TestCase):
    def test_status(self):
        self.assertEqual(recovery.admin_status(sample()), {"exists": True, "active": True})

    def test_update_preserves_users(self):
        out = recovery.changed_snapshot(sample(), "SenhaNovaTesteABC123!")
        conn = recovery._load_snapshot(out)
        try:
            self.assertEqual(conn.execute("SELECT count(*) FROM users").fetchone()[0], 2)
            self.assertTrue(server.verify("SenhaNovaTesteABC123!",
                conn.execute("SELECT password_hash FROM users WHERE role='admin'").fetchone()[0]))
        finally:
            conn.close()

    def test_short_value(self):
        with self.assertRaises(recovery.AdminRecoveryError):
            recovery.changed_snapshot(sample(), "curta")


if __name__ == "__main__":
    unittest.main()
