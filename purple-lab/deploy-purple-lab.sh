#!/bin/bash
# Déploie le lab purple team (WAF + Zero Trust Okta) sur la VM cible de la DMZ.
# À exécuter depuis cette VM (Docker installé, sortant filtré via Squid/pfSense : voir README).
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

CERT_DIR="certs"

if docker compose version >/dev/null 2>&1; then
  COMPOSE="docker compose"
else
  COMPOSE="docker-compose"
fi

if [ ! -f .env ]; then
  echo "❌ .env absent — copier .env.example en .env et renseigner les variables Okta avant de continuer." >&2
  exit 1
fi

echo "🔐 Certificat TLS auto-signé pour oauth2-proxy (si absent)..."
mkdir -p "$CERT_DIR"
if [ ! -f "$CERT_DIR/tls.crt" ]; then
  openssl req -x509 -newkey rsa:2048 -nodes -days 365 \
    -keyout "$CERT_DIR/tls.key" -out "$CERT_DIR/tls.crt" \
    -subj "/CN=purple-lab.local"
  # 644 et non 600 : oauth2-proxy lit ce fichier en tant qu'utilisateur non-root du conteneur, pas
  # en tant que u-bunt-yuh (propriétaire du fichier côté hôte).
  chmod 644 "$CERT_DIR/tls.key"
else
  echo "   déjà présent, on le garde."
fi

mkdir -p forwarder-output

echo "🚀 $COMPOSE up..."
$COMPOSE up -d --build

echo
echo "✅ Lab purple team démarré :"
echo "   - https://<ip-de-cette-vm>/ : Juice Shop derrière oauth2-proxy (Okta) + WAF ModSecurity"
echo "   - journal WAF réduit : forwarder-output/modsec-events.json (à raccorder à un agent Wazuh)"
