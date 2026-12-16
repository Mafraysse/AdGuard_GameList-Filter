#!/bin/bash
# Conservé pour compatibilité : la vérification est faite par check_urls.py.
# ./check_urls.sh           -> vérifie et liste, ne modifie rien
# ./check_urls.sh --apply   -> supprime après confirmation et régénère le profil
cd "$(dirname "$0")"
exec python3 check_urls.py "$@"
