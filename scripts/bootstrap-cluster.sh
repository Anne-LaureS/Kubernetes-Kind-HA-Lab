#!/bin/bash
# Reconstruit le cluster KinD et tout ce qui peut l'être sans secret interactif : Ingress NGINX,
# applications v1/v2, kube-prometheus-stack, Elasticsearch/Metricbeat, Wazuh. Reprend l'ordre et
# les commandes du README (sections 5 à 9, puis 12). Après ce script, il reste à lancer à la main :
#   scripts/deploy-ingress.sh         (certificat TLS + Ingress HTTPS)
#   scripts/deploy-oauth2-proxy.sh    (SSO Okta devant Wazuh — demande les identifiants Okta)
#   scripts/deploy-okta-system-log.sh (collecteur du journal système Okta — demande la clé/l'organisation)
#   scripts/deploy-grafana.sh         (dashboards, alertes — demande ALERT_EMAIL et API_KEY)
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
export PATH="$PATH:/snap/bin"

echo "☸️  Cluster KinD..."
kind create cluster --config kind-config.yaml
kubectl get nodes

echo "🌐 Ingress NGINX..."
kubectl apply -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/main/deploy/static/provider/kind/deploy.yaml
kubectl -n ingress-nginx wait --for=condition=available --timeout=180s deployment/ingress-nginx-controller
kubectl -n ingress-nginx patch deployment ingress-nginx-controller --type=json -p='[
  {"op": "add", "path": "/spec/template/spec/containers/0/args/-", "value": "--enable-metrics=true"},
  {"op": "add", "path": "/spec/template/spec/containers/0/ports/-", "value": {"name": "metrics", "containerPort": 10254, "protocol": "TCP"}}
]'
kubectl -n ingress-nginx patch service ingress-nginx-controller --type=json -p='[
  {"op": "add", "path": "/spec/ports/-", "value": {"name": "metrics", "port": 10254, "targetPort": "metrics", "protocol": "TCP"}}
]'
kubectl -n ingress-nginx patch deployment ingress-nginx-controller --type=json -p='[
  {"op": "add", "path": "/spec/template/spec/nodeSelector/kubernetes.io~1hostname", "value": "kind-control-plane"}
]'
kubectl -n ingress-nginx rollout status deployment/ingress-nginx-controller --timeout=180s

echo "📦 Applications v1 et v2..."
docker build -t demo:v1 app/v1
kind load docker-image demo:v1 --name kind
kubectl label node kind-control-plane ingress-ready=true --overwrite
kubectl apply -f manifests/demo-v1.yaml

docker build -t demo:v2 app/v2
kind load docker-image demo:v2 --name kind
kubectl apply -f manifests/demo-v2.yaml

kubectl apply -f manifests/ingress.yaml
kubectl apply -f manifests/hpa-demo-v1.yaml

echo "📊 kube-prometheus-stack..."
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts >/dev/null
helm repo add grafana https://grafana.github.io/helm-charts >/dev/null
helm repo update >/dev/null
helm install monitoring prometheus-community/kube-prometheus-stack -n monitoring --create-namespace \
  --wait --timeout 10m
kubectl apply -f ingress-servicemonitor.yaml

echo "🔎 Elasticsearch et Metricbeat..."
kubectl apply -f monitoring/elasticsearch.yaml
kubectl apply -f monitoring/metricbeat.yaml
kubectl -n monitoring wait --for=condition=ready --timeout=180s pod -l app=elasticsearch
kubectl apply -f monitoring/elasticsearch-datasource.yaml

echo "🛡️  Wazuh..."
./scripts/deploy-wazuh.sh

echo
echo "✅ Bootstrap de base terminé. Reste à lancer à la main :"
echo "   scripts/deploy-ingress.sh"
echo "   scripts/deploy-oauth2-proxy.sh"
echo "   scripts/deploy-okta-system-log.sh cle   (puis config <organisation>.okta.com <client_id>)"
echo "   scripts/deploy-grafana.sh  (ALERT_EMAIL et API_KEY requis dans l'environnement)"
