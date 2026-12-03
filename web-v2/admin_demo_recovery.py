"""Recuperação local e explícita da senha do administrador DEMO do CT Pulse.

Não altera código do servidor, não cria endpoints e não executa no Render.
Usa a mesma credencial Firebase privada configurada no computador do dono.

Uso:
    python admin_demo_recovery.py status
    python admin_demo_recovery.py reset

Ao redefinir, somente o hash da conta admin@ctpulse.com e as sessões
dessa conta são modificados no snapshot SQL remoto. Firebase transaction
evita substituir alterações simultâneas feitas pelo aplicativo.
"""
import argparse
import getpass
import sqlite3
import sys
import zlib
from datetime import datetime, timezone

ADMIN_EMAIL = "admin@ctpulse.com"
PROJECT_ID = "ct-pulse"


class AdminRecoveryError(RuntimeError):
    pass


def _load_snapshot(blob):
    from firestore_sql_bridge import _decode_sql
    if not isinstance(blob, bytes):
        raise AdminRecoveryError("Snapshot remoto ausente ou inválido.")
    connection = sqlite3.connect(":memory:", isolation_level=None)
    connection.row_factory = sqlite3.Row
    try:
        connection.execute("PRAGMA foreign_keys=OFF")
        connection.executescript(_decode_sql(blob))
        connection.execute("PRAGMA foreign_keys=ON")
        if connection.execute("PRAGMA foreign_key_check").fetchone():
            raise AdminRecoveryError("Integridade referencial comprometida; nenhuma alteração feita.")
        return connection
    except Exception:
        connection.close()
        raise


def _find_admin(connection):
    rows = connection.execute(
        "SELECT id,email,role,active,password_hash FROM users WHERE lower(email)=?",
        (ADMIN_EMAIL,),
    ).fetchall()
    if len(rows) != 1 or rows[0]["role"] != "admin":
        raise AdminRecoveryError("Conta administrativa demo não encontrada.")
    return rows[0]


def admin_status(blob):
    """Consulta sem alterar o banco e sem exibir dados privados."""
    conn = _load_snapshot(blob)
    try:
        user = _find_admin(conn)
        return {"exists": True, "active": bool(user["active"])}
    finally:
        conn.close()


def changed_snapshot(blob, new_password):
    """Função pura: substitui apenas senha administrativa e sessões dela."""
    import server
    from firestore_sql_bridge import MAX_COMPRESSED_BYTES, MAX_UNCOMPRESSED_BYTES

    if not isinstance(new_password, str) or not 12 <= len(new_password) <= 128:
        raise AdminRecoveryError("A nova senha deve conter de 12 a 128 caracteres.")

    connection = _load_snapshot(blob)
    try:
        user = _find_admin(connection)
        if not user["active"]:
            raise AdminRecoveryError("Administrador inativo: procure a causa antes de redefinir.")
        new_hash = server.hash_password(new_password)
        connection.execute("BEGIN IMMEDIATE")
        connection.execute(
            "UPDATE users SET password_hash=? WHERE id=? AND role='admin'",
            (new_hash, user["id"]),
        )
        if connection.execute("SELECT changes()").fetchone()[0] != 1:
            raise AdminRecoveryError("Atualização não confirmou um administrador.")
        # Revoga sessões administrativas antigas sem tocar nas de alunos/professores.
        connection.execute("DELETE FROM sessions WHERE user_id=?", (user["id"],))
        connection.commit()

        sql_data = "\n".join(connection.iterdump()).encode("utf-8")
        if len(sql_data) > MAX_UNCOMPRESSED_BYTES:
            raise AdminRecoveryError("Snapshot maior que o limite seguro do modo demonstrativo.")
        result = zlib.compress(sql_data, level=6)
        if len(result) > MAX_COMPRESSED_BYTES:
            raise AdminRecoveryError("Snapshot comprimido maior que o limite permitido.")
        # Valida que o dump atualizado pode ser restaurado antes de gravar remotamente.
        check = _load_snapshot(result)
        try:
            account = _find_admin(check)
            if not server.verify(new_password, account["password_hash"]):
                raise AdminRecoveryError("Falha ao validar a nova senha.")
        finally:
            check.close()
        return result
    finally:
        connection.close()


def run_status(client):
    from firestore_sql_bridge import COLLECTION, DOCUMENT
    ref = client.collection(COLLECTION).document(DOCUMENT)
    snap = ref.get()
    if not snap.exists:
        raise AdminRecoveryError("Banco demo não inicializado.")
    data = snap.to_dict() or {}
    if data.get("schema_version") != 1:
        raise AdminRecoveryError("Versão do snapshot não reconhecida.")
    info = admin_status(data.get("sqlite_dump_zlib"))
    print("Conta admin demo encontrada.")
    print("Situação:", "ativa" if info["active"] else "inativa")
    print("Nenhuma informação de senha foi exibida ou alterada.")


def run_reset(client, new_password):
    from google.cloud import firestore
    from firestore_sql_bridge import COLLECTION, DOCUMENT

    ref = client.collection(COLLECTION).document(DOCUMENT)

    @firestore.transactional
    def update(tx):
        snap = ref.get(transaction=tx)
        if not snap.exists:
            raise AdminRecoveryError("Banco demo não inicializado.")
        data = snap.to_dict() or {}
        if data.get("schema_version") != 1:
            raise AdminRecoveryError("Versão do snapshot não reconhecida.")
        new_blob = changed_snapshot(data.get("sqlite_dump_zlib"), new_password)
        tx.update(ref, {
            "sqlite_dump_zlib": new_blob,
            "updated_at_utc": datetime.now(timezone.utc).isoformat(),
        })

    update(client.transaction(max_attempts=5))
    print("Senha administrativa DEMO redefinida com sucesso.")
    print("Sessões antigas do administrador foram encerradas.")
    print("Alunos, professores, turmas, avisos e mensalidades foram preservados.")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Recuperação local do administrador de DEMONSTRAÇÃO.")
    parser.add_argument("action", choices=("status", "reset"))
    args = parser.parse_args(argv)

    from firebase_store import get_firestore_client
    from firebase_store import _configuration
    project_id, _ = _configuration()
    if project_id != PROJECT_ID:
        raise AdminRecoveryError("Projeto Firebase inesperado: operação interrompida.")
    client = get_firestore_client()
    if args.action == "status":
        run_status(client)
        return

    print("ATENÇÃO: a redefinição será aplicada à conta demo compartilhada")
    print("pelo CT Pulse Firestore Staging e Native Lab (projeto ct-pulse).")
    confirm = input("Digite REDEFINIR para continuar: ").strip()
    if confirm != "REDEFINIR":
        print("Cancelado. Nenhuma alteração efetuada.")
        return

    new_password = getpass.getpass("Nova senha administrativa (12+ caracteres): ")
    repeated = getpass.getpass("Repita a nova senha: ")
    if new_password != repeated:
        raise AdminRecoveryError("As duas senhas não conferem.")
    run_reset(client, new_password)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        # Não registrar hash, senha, dump ou stack trace potencialmente sensível.
        print("Operação não concluída: " + type(exc).__name__, file=sys.stderr)
        sys.exit(1)
