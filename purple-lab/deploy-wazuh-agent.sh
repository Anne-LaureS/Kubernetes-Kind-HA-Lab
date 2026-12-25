#!/bin/bash
# Installe et enregistre l'agent Wazuh sur cette VM (cible du lab purple team), avec un localfile
# sur le journal WAF réduit (forwarder-output/modsec-events.json). À exécuter sur la VM elle-même,
# une fois les port-forwards Windows (1514/1515, voir README section 15) en place.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

: "${WAZUH_MANAGER_IP:?Définir WAZUH_MANAGER_IP (IP du port-forward Windows, ex. 192.168.50.102)}"
: "${WAZUH_REGISTRATION_PASSWORD:?Définir WAZUH_REGISTRATION_PASSWORD (wazuh/secrets/wazuh-authd-pass-secret.yaml)}"
AGENT_NAME="${AGENT_NAME:-purple-lab-$(hostname)}"
SQUID_PROXY="${SQUID_PROXY:-http://192.168.50.1:3128}"
WAZUH_VERSION="${WAZUH_VERSION:-4.14.11-1}"
FORWARDER_OUTPUT="$(pwd)/forwarder-output/modsec-events.json"

if [ "$(id -u)" -ne 0 ]; then
  echo "❌ À exécuter en root (sudo) : l'installation du paquet et l'enregistrement de l'agent en ont besoin." >&2
  exit 1
fi

if [ ! -d /var/ossec ]; then
  echo "📦 Installation du paquet wazuh-agent $WAZUH_VERSION..."
  echo "   ⚠️ nécessite que packages.wazuh.com soit autorisé dans la whitelist Squid de pfSense."
  curl -fso /tmp/wazuh.gpg https://packages.wazuh.com/key/GPG-KEY-WAZUH
  gpg --no-default-keyring --keyring /usr/share/keyrings/wazuh.gpg --import /tmp/wazuh.gpg
  echo "deb [signed-by=/usr/share/keyrings/wazuh.gpg] https://packages.wazuh.com/4.x/apt/ stable main" \
    > /etc/apt/sources.list.d/wazuh.list
  {
    echo "Acquire::http::Proxy \"$SQUID_PROXY\";"
    echo "Acquire::https::Proxy \"$SQUID_PROXY\";"
  } > /etc/apt/apt.conf.d/95proxy
  # Seul le dépôt Wazuh est interrogé : les dépôts Ubuntu par défaut ne sont pas dans la whitelist
  # Squid et feraient échouer un "apt-get update" classique.
  apt-get update -qq -o Dir::Etc::sourcelist="sources.list.d/wazuh.list" \
    -o Dir::Etc::sourceparts="-" -o APT::Get::List-Cleanup="0"
  apt-get install -y "wazuh-agent=$WAZUH_VERSION"
else
  echo "📦 wazuh-agent déjà installé, on passe à la configuration."
fi

echo "⚙️  Configuration (manager, localfile du journal WAF)..."
sed -i "s|<address>.*</address>|<address>$WAZUH_MANAGER_IP</address>|" /var/ossec/etc/ossec.conf

if ! grep -q "$FORWARDER_OUTPUT" /var/ossec/etc/ossec.conf; then
  python3 - "$FORWARDER_OUTPUT" <<'PYEOF'
import sys
path = "/var/ossec/etc/ossec.conf"
forwarder_output = sys.argv[1]
with open(path) as f:
    content = f.read().rstrip()
assert content.endswith("</ossec_config>")
localfile = f"""  <localfile>
    <log_format>json</log_format>
    <location>{forwarder_output}</location>
  </localfile>
</ossec_config>
"""
content = content[: -len("</ossec_config>")] + localfile
with open(path, "w") as f:
    f.write(content)
PYEOF
fi

if [ ! -f /var/ossec/etc/client.keys ] || [ ! -s /var/ossec/etc/client.keys ]; then
  echo "🔑 Enregistrement auprès du manager ($WAZUH_MANAGER_IP:1515)..."
  /var/ossec/bin/agent-auth -m "$WAZUH_MANAGER_IP" -p 1515 -A "$AGENT_NAME" -P "$WAZUH_REGISTRATION_PASSWORD"
else
  echo "🔑 Agent déjà enregistré (client.keys présent), on garde la clé existante."
fi

systemctl enable wazuh-agent --now
systemctl restart wazuh-agent

echo
echo "✅ Agent Wazuh installé et enregistré ($AGENT_NAME)."
echo "   Vérifier côté manager : kubectl -n wazuh exec wazuh-manager-master-0 -- /var/ossec/bin/agent_control -l"
