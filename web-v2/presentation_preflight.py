"""Checklist de prontidão da versão demonstrativa, somente leitura.

Conecta ao projeto Firebase configurado, valida o snapshot existente e os
principais registros. Não altera nenhuma senha, documento ou cadastro.
"""
import sqlite3
import sys
from firestore_sql_bridge import COLLECTION, DOCUMENT, _decode_sql


class PresentationNotReady(RuntimeError):
    pass


def inspect_demo_snapshot(blob):
    if not isinstance(blob, bytes):
        raise PresentationNotReady("Snapshot da apresentação ausente.")
    connection = sqlite3.connect(":memory:", isolation_level=None)
    try:
        connection.execute("PRAGMA foreign_keys=OFF")
        connection.executescript(_decode_sql(blob))
        connection.execute("PRAGMA foreign_keys=ON")
        if connection.execute("PRAGMA foreign_key_check").fetchone() is not None:
            raise PresentationNotReady("Integridade referencial inválida.")
        admin = connection.execute(
            "SELECT active,role FROM users WHERE lower(email)=?",
            ("admin@ctpulse.com",)
        ).fetchall()
        if len(admin) != 1 or admin[0][1] != "admin" or not admin[0][0]:
            raise PresentationNotReady("Conta admin demonstrativa indisponível.")
        counts = {}
        for table in ("users", "classes", "enrollments", "notices", "payments"):
            counts[table] = connection.execute(
                "SELECT COUNT(*) FROM " + table
            ).fetchone()[0]
        if counts["users"] < 1:
            raise PresentationNotReady("Não há usuários para demonstração.")
        return counts
    finally:
        connection.close()


def check_remote():
    from firebase_store import _configuration, get_firestore_client
    project_id, _ = _configuration()
    if project_id != "ct-pulse":
        raise PresentationNotReady("Projeto Firebase incorreto.")
    ref = get_firestore_client().collection(COLLECTION).document(DOCUMENT)
    snap = ref.get()
    if not snap.exists:
        raise PresentationNotReady(
            "Snapshot original não encontrado; base vazia não será criada."
        )
    data = snap.to_dict() or {}
    if data.get("schema_version") != 1:
        raise PresentationNotReady("Versão do banco inesperada.")
    return inspect_demo_snapshot(data.get("sqlite_dump_zlib"))


def main():
    try:
        counts = check_remote()
        print("CT Pulse — base Firebase demonstrativa validada (somente leitura).")
        print("Conta admin: ativa.")
        print("Registros disponíveis: " + ", ".join(
            f"{key}={value}" for key, value in counts.items()
        ))
        print("Nenhum registro foi alterado ou criado.")
    except Exception as exc:
        # Evita vazamento acidental de credenciais, conteúdo do banco ou tokens.
        print("CT Pulse não está pronto: " + type(exc).__name__, file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
