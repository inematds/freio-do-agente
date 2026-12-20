#!/bin/sh
# Exemplo apenas: não instala hook nem modifica configuração.
# Use o mesmo FREIO_ESTADO absoluto do vigia. Seguro exige confirmação
# por ação; este exemplo não concede confirmação automática.
set -eu
case "${CLAUDE_PROJECT_DIR:-}" in /*) ;; *) exit 2 ;; esac
case "${FREIO_ESTADO:-}" in /*) ;; *) exit 2 ;; esac
cd "$CLAUDE_PROJECT_DIR" || exit 2
/usr/bin/python3 -m freio --estado "$FREIO_ESTADO" hook || exit 2
