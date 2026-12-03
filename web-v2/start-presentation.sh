#!/usr/bin/env bash
# CT Pulse V2 — versão de apresentação com banco Firebase persistente existente.
# Falha com segurança se os dados da demonstração não estiverem disponíveis.
set -euo pipefail

: "${FIREBASE_PROJECT_ID:?Configure FIREBASE_PROJECT_ID no Render.}"
if [[ "${FIREBASE_PROJECT_ID}" != "ct-pulse" ]]; then
  echo "FIREBASE_PROJECT_ID não corresponde ao projeto esperado." >&2
  exit 1
fi
: "${FIREBASE_SERVICE_ACCOUNT_JSON:?Configure o JSON privado no Environment do Render.}"
if [[ "${CT_SECURE_COOKIE:-0}" != "1" ]]; then
  echo "CT_SECURE_COOKIE deve ser 1 (HTTPS)." >&2
  exit 1
fi

# O banco já existe; jamais semear uma nova base automaticamente se a origem sumir.
export CT_PERSISTENCE=firestore
export CT_FIRESTORE_DEMO_SEED=0
export CT_PAYMENT_DEMO=1
export CT_ALLOW_SIGNUP="${CT_ALLOW_SIGNUP:-0}"

if [[ "${CT_ALLOW_SIGNUP}" != "0" && "${CT_ALLOW_SIGNUP}" != "1" ]]; then
  echo "CT_ALLOW_SIGNUP deve ser 0 ou 1." >&2
  exit 1
fi

python presentation_preflight.py
exec gunicorn --bind "0.0.0.0:${PORT:-10000}" --workers 1 --threads 2 --timeout 90 server:app
