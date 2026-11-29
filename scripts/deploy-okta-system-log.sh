#!/bin/bash
# Journal système Okta dans Wazuh : clé de l'application de service, Secret Kubernetes, déploiement.
#
#   scripts/deploy-okta-system-log.sh cle
#       Crée la paire de clés RSA 2048 de l'application de service « wazuh-okta-logs ». La clé privée
#       va directement dans le Secret Kubernetes wazuh/okta-system-log (fichier temporaire en mémoire,
#       supprimé aussitôt) ; la clé publique (JWK) est affichée, à coller dans Okta. Refuse de
#       remplacer une clé existante sans ROTATION=1.
#
#   scripts/deploy-okta-system-log.sh config <organisation>.okta.com <client_id>
#       Complète le Secret avec l'organisation Okta et l'ID client, puis déploie : configuration et
#       règles du manager, redémarrage du master. Le collecteur lit le journal à la minute suivante.
#
# Rien n'est écrit dans le dépôt : le Secret n'existe que dans le cluster.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
NS=wazuh
SECRET=okta-system-log

b64url() { base64 -w0 | tr '+/' '-_' | tr -d '='; }

case "${1:-}" in
  cle)
    if kubectl -n "$NS" get secret "$SECRET" >/dev/null 2>&1 && [ "${ROTATION:-0}" != 1 ]; then
      echo "Le Secret $SECRET existe déjà. Rotation : ROTATION=1 $0 cle, puis ajouter la nouvelle clé publique dans Okta." >&2
      exit 1
    fi
    tmp=$(mktemp -d /dev/shm/okta-key.XXXXXX)
    trap 'rm -rf "$tmp"' EXIT
    umask 077
    openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:2048 -out "$tmp/key.pem" 2>/dev/null
    modulus_hex=$(openssl rsa -in "$tmp/key.pem" -noout -modulus | cut -d= -f2)
    n=$(printf '%s' "$modulus_hex" | xxd -r -p | b64url)
    e=AQAB
    # kid : empreinte SHA-256 du module et de l'exposant (même règle que New-OktaServiceKey.ps1).
    kid=$( { printf '%s' "$modulus_hex" | xxd -r -p; printf '\x01\x00\x01'; } | openssl dgst -sha256 -binary | b64url)
    # Domaine et ID client repris s'ils existent (rotation), sinon renseignés par « config ».
    domain=$(kubectl -n "$NS" get secret "$SECRET" -o jsonpath='{.data.domain}' 2>/dev/null | base64 -d || true)
    client_id=$(kubectl -n "$NS" get secret "$SECRET" -o jsonpath='{.data.client_id}' 2>/dev/null | base64 -d || true)
    kubectl -n "$NS" create secret generic "$SECRET" --from-file=key.pem="$tmp/key.pem" \
      --from-literal=kid="$kid" --from-literal=domain="$domain" --from-literal=client_id="$client_id" \
      --dry-run=client -o yaml | kubectl apply -f - >/dev/null
    echo "Clé privée dans le Secret $NS/$SECRET (kid $kid)."
    echo "Clé publique à coller dans Okta (Applications > wazuh-okta-logs > General > Public keys > Add key) :"
    printf '{"kty":"RSA","kid":"%s","use":"sig","alg":"RS256","e":"%s","n":"%s"}\n' "$kid" "$e" "$n"
    ;;
  config)
    domain=${2:?organisation Okta, ex. integrator-1234567.okta.com}
    client_id=${3:?ID client de l\'application wazuh-okta-logs}
    kubectl -n "$NS" get secret "$SECRET" >/dev/null || { echo "Créer d'abord la clé : $0 cle" >&2; exit 1; }
    kubectl -n "$NS" patch secret "$SECRET" --type merge -p \
      "{\"stringData\":{\"domain\":\"$domain\",\"client_id\":\"$client_id\"}}" >/dev/null
    kubectl apply -k wazuh-envs/kind-env >/dev/null
    kubectl -n "$NS" rollout restart statefulset/wazuh-manager-master
    kubectl -n "$NS" rollout status statefulset/wazuh-manager-master --timeout=300s
    echo "Collecteur configuré : lecture du journal Okta chaque minute -> /var/ossec/logs/okta/okta-system-log.json"
    ;;
  *)
    sed -n '2,16p' "$0" | sed 's/^# \{0,1\}//'
    exit 1
    ;;
esac
