<p align="center">
  <img src="assets/logo.png" width="180" alt="Logo Kubernetes KinD HA Lab" />
</p>

# Kubernetes KinD HA Lab

![Kubernetes](https://img.shields.io/badge/Kubernetes-326CE5?logo=kubernetes&logoColor=white)
![kind](https://img.shields.io/badge/kind-3D3D3D?logo=kubernetes&logoColor=white)
![Elasticsearch](https://img.shields.io/badge/Elasticsearch-005571?logo=elasticsearch&logoColor=white)
![Wazuh](https://img.shields.io/badge/Wazuh-3585F9?logoColor=white)
![Okta](https://img.shields.io/badge/Okta-007DC1?logo=okta&logoColor=white)
![Grafana API](https://img.shields.io/badge/Grafana_API-F46800?logo=grafana&logoColor=white)
![OWASP Juice Shop](https://img.shields.io/badge/OWASP_Juice_Shop-1A2B3C?logo=owasp&logoColor=white)
![pfSense](https://img.shields.io/badge/pfSense-212121?logoColor=white)
![Suricata](https://img.shields.io/badge/Suricata-CC0000?logoColor=white)
![Squid](https://img.shields.io/badge/Squid-00576C?logoColor=white)
![CI](https://github.com/Anne-LaureS/Kubernetes-Kind-HA-Lab/actions/workflows/grafana-deploy.yml/badge.svg)
[![Licence MIT](https://img.shields.io/badge/licence-MIT-green)](LICENSE)

---

### *Cluster multi‑nœuds, ingress, déploiements v1/v2, services et monitoring complet*

Ce projet met en place un environnement Kubernetes local **reproductible**, basé sur **KinD** (Kubernetes in Docker), avec :

- un **cluster HA** (1 control-plane + 2 workers)
- un **Ingress NGINX** fonctionnel
- deux versions d’une application (v1 / v2)
- un **Service** + **Ingress** pour exposer l’app
- un **stack de monitoring complet** (Prometheus, Grafana, Alertmanager) via kube‑prometheus‑stack
- **Elasticsearch** + **Metricbeat** pour la santé du cluster ES lui-même
- un **SIEM Wazuh** (manager, indexer, dashboard) déployé en single-node sur le cluster, alimenté par le
  contrôleur de domaine du lab IAM (bastion, accès juste-à-temps) et par le journal système Okta

Ce lab est conçu pour l’expérimentation et la démonstration de concepts Kubernetes dans un environnement maîtrisé.

<p align="center">
  <img src="screenshots/dashboard.png" width="90%" alt="Dashboard Grafana Kubernetes HA Overview" />
  <br/>
  <sub>Dashboard Grafana Kubernetes HA Overview</sub>
  <br/><br/>
</p>

---

### 🗺️ En un coup d'œil

Le risque traité (en rouge), ce que fait le dépôt, ce qu'il apporte. Une couleur par dépôt, la même dans tout le portfolio.

```mermaid
%%{init: {"flowchart":{"wrappingWidth":220}}}%%
flowchart TB
  R["❓ Un service doit tenir<br/>la perte d'un nœud, et ce qui<br/>contourne les contrôles doit se voir"]:::risk
  APP["☸️ Cluster KinD HA<br/>1 control-plane + 2 workers,<br/>applications v1 / v2, répliques,<br/>autoscaling (HPA), Ingress"]:::k8s
  OK["🔑 Okta<br/>SSO devant le dashboard Wazuh,<br/>journal système"]:::okta
  PAM["⏱️ DC1 du lab IAM<br/>bastion, juste-à-temps"]:::pam
  MON["☸️ Observabilité<br/>Prometheus, Grafana,<br/>Alertmanager, Elasticsearch"]:::k8s
  PURP["🟣 Lab Purple Team<br/>WAF ModSecurity, Zero Trust Okta,<br/>pfSense, Suricata, Squid"]:::pam
  W["☸️ SIEM Wazuh<br/>règles locales testées"]:::k8s
  V["✅ Disponibilité mesurée,<br/>et alerte sur RDP hors bastion,<br/>privilège hors JIT, jeton ou rôle Okta,<br/>attaque WAF ou réseau bloquée"]:::value
  R --> APP
  APP --> MON
  OK --> W
  PAM --> W
  PURP --> W
  MON --> V
  W --> V
  classDef risk fill:#fee2e2,stroke:#dc2626,stroke-width:2px,color:#7f1d1d
  classDef value fill:#ffffff,stroke:#1f2328,stroke-width:2px,color:#1f2328
  classDef ad fill:#ffffff,stroke:#8c959f,stroke-dasharray:4 3,color:#1f2328
  classDef aud fill:#ccfbf1,stroke:#0d9488,stroke-width:2px,color:#1f2328
  classDef rec fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#1f2328
  classDef jml fill:#fef9c3,stroke:#ca8a04,stroke-width:2px,color:#1f2328
  classDef pam fill:#ffedd5,stroke:#ea580c,stroke-width:2px,color:#1f2328
  classDef okta fill:#dbeafe,stroke:#2563eb,stroke-width:2px,color:#1f2328
  classDef bind fill:#fce7f3,stroke:#db2777,stroke-width:2px,color:#1f2328
  classDef k8s fill:#ede9fe,stroke:#7c3aed,stroke-width:2px,color:#1f2328
  classDef gov fill:#e2e8f0,stroke:#475569,stroke-width:2px,color:#1f2328
```

### 📑 Sommaire

1. [Architecture du projet](#️-1-architecture-du-projet)
2. [Prérequis](#-2-prérequis)
3. [Cloner le repository](#-3-cloner-le-repository-github-dans-wsl)
4. [Structure du repo](#-4-structure-du-repo)
5. [Création du cluster KinD HA](#-5-création-du-cluster-kind-ha)
6. [Installation de l'Ingress NGINX](#-6-installation-de-lingress-nginx)
7. [Déploiement des applications v1 et v2](#-7-déploiement-des-applications-v1-et-v2)
8. [Installation du monitoring](#-8-installation-du-monitoring-kubeprometheusstack)
9. [Elasticsearch et Metricbeat](#-9-installation-delasticsearch-et-metricbeat)
10. [Accès à Grafana](#-10-accès-à-grafana)
11. [Dashboard personnalisé](#️-11-dashboard-personnalisé-cluster-overview)
12. [Installation de Wazuh (SIEM)](#️-12-installation-de-wazuh-siem)
13. [Mettre le labo en pause / le reprendre](#️-13-mettre-le-labo-en-pause--le-reprendre)
14. [Nettoyage](#-14-nettoyage-du-cluster-et-des-images-docker-inutiles)
15. [Lab Purple Team : WAF + Zero Trust + Segmentation/Détection](#-15-lab-purple-team--waf--zero-trust--segmentationdétection-en-cours)

---

# 🏗️ 1. Architecture du projet

### 🔹 Cluster KinD HA
- 1 node **control-plane**
- 2 nodes **workers**
- réseau Docker interne
- Ingress exposé via NodePort

### 🔹 Applications
- `app-v1`
- `app-v2`
- Service ClusterIP
- Ingress HTTP (domaines locaux)

### 🔹 Observabilité
- **Prometheus** → collecte des métriques
- **Grafana** → visualisation
- **Alertmanager** → gestion des alertes
- **Elasticsearch**

### 🔹 SIEM
- **Wazuh manager** (master + worker) → collecte et analyse d'événements de sécurité : agent de DC1,
  journal système Okta (collecteur OAuth 2.0 dans le master)
- **Wazuh indexer** → stockage (fork d'OpenSearch, cluster distinct de l'Elasticsearch de la section 9)
- **Wazuh dashboard** → visualisation des alertes de sécurité

---

# 🧰 2. Prérequis

- Docker Desktop  (WSL Integration -> Ubuntu activé)
- kubectl
- KinD
- Helm
- WSL Ubuntu
- `openssl` (certificat TLS et mot de passe de l'Ingress, `scripts/deploy-ingress.sh`)
- **Un fournisseur d'identité OIDC pour le SSO devant Wazuh** — ici un tenant **Okta** avec les droits
  d'administration pour y créer une application (testé avec l'offre gratuite Okta Integrator) : voir
  « SSO Okta devant le dashboard Wazuh », section 10. Il n'est utile que pour l'adresse
  `https://wazuh.localhost`. Sans Okta, tout le reste du lab fonctionne : on ouvre simplement Wazuh
  avec le `port-forward` de la section 12 (`https://127.0.0.1:8443`).
- **~7-8 Go de RAM disponibles** pour Docker Desktop une fois tout le lab démarré (3 nœuds + stack
  de monitoring + Elasticsearch + Wazuh) — voir section 13 pour mettre le lab en pause entre deux
  utilisations

---

# ♾ 3. Cloner le repository GitHub dans WSL

Les sections suivantes utilisent des fichiers de ce repo (`kind-config.yaml`, `manifests/`,
`monitoring/`...) — cloner en premier :

```bash
cd ~
git clone https://github.com/Anne-LaureS/Kubernetes-Kind-HA-Lab.git
cd Kubernetes-Kind-HA-Lab
```

---

# 📚 4. Structure du repo

```
Kubernetes-Kind-HA-Lab/
├── kind-config.yaml
├── ingress-servicemonitor.yaml
├── .gitignore
├── LICENSE
├── assets/
│   └── logo.png
├── app/
│   ├── v1/
│   │   ├── index.html
│   │   └── Dockerfile
│   └── v2/
│       ├── index.html
│       └── Dockerfile
├── grafana/
│   ├── dashboard.json
│   ├── elasticsearch-dashboard.json
│   ├── alerts/
│   │   ├── cpu-cluster.json
│   │   ├── http-rps.json
│   │   ├── latency-p95.json
│   │   └── ram-cluster.json
│   ├── contact-points/
│   │   └── email.json
│   └── notification-policies/
│       └── default.json
├── scripts/
│   ├── bootstrap-cluster.sh       (reconstruit le cluster et tout ce qui peut l'être sans secret)
│   ├── deploy-grafana.sh
│   ├── deploy-ingress.sh
│   ├── deploy-oauth2-proxy.sh
│   ├── deploy-okta-system-log.sh  (clé et configuration du collecteur Okta)
│   ├── deploy-wazuh.sh
│   └── test-wazuh-rules.sh       (tests des règles locales et du collecteur)
├── .github/
│   └── workflows/
│       ├── grafana-deploy.yml
│       └── wazuh-tests.yml
├── monitoring/
│   ├── elasticsearch.yaml
│   ├── elasticsearch-datasource.yaml
│   └── metricbeat.yaml
├── wazuh/
│   ├── kustomization.yml
│   ├── base/
│   ├── certs/                  (générés localement, non commités)
│   ├── secrets/
│   ├── wazuh_managers/       (wazuh_conf/ : configuration, règles locales ; okta/ : collecteur)
│   ├── tests/                (évènements de test, injecteur, tests du collecteur)
│   └── indexer_stack/
├── ingress-certs/          (certificat TLS de l'Ingress, généré localement, non commité)
├── wazuh-envs/
│   └── kind-env/
│       ├── kustomization.yml
│       ├── storage-class.yaml
│       ├── indexer-resources.yaml
│       └── wazuh-resources.yaml
├── manifests/
│   ├── configmap-v1.yaml
│   ├── configmap-v2.yaml
│   ├── demo-v1.yaml
│   ├── demo-v2.yaml
│   ├── hpa-demo-v1.yaml
│   ├── hpa-v2.yaml
│   ├── ingress.yaml
│   ├── ingress-services.yaml
│   └── oauth2-proxy.yaml
├── purple-lab/               (lab purple team : WAF, Zero Trust Okta, Squid ; voir section 15)
│   ├── docker-compose.yml
│   ├── .env.example
│   ├── deploy-purple-lab.sh
│   ├── deploy-wazuh-agent.sh
│   ├── modsec-forwarder.py
│   ├── Dockerfile.forwarder
│   ├── wazuh-syslog-relay/   (relais TCP<->UDP, syslog Suricata ; voir section 15)
│   │   ├── tcp_udp_relay.py
│   │   └── udp-relay-syslog.ps1
│   └── certs/                (certificat TLS auto-signé, généré localement, non commité)
├── screenshots/
│   ├── dashboard.png
│   ├── alert-rule.png
│   ├── elasticsearch.png
│   ├── wazuh-dashboard.png
│   ├── wazuh-alertes-okta.png
│   ├── wazuh-synchro-jml-okta.png
│   ├── wazuh-alerte-rdp-hors-bastion.png
│   ├── wazuh-alerte-rdp-regle.png
│   ├── wazuh-alerte-hors-jit.png
│   ├── grafana-home.png
│   ├── okta-app.png
│   ├── okta-deploy.png
│   ├── okta-redirect-uris.png
│   ├── purple-lab-juice-shop.png
│   ├── purple-lab-waf-okta-app.png
│   ├── purple-lab-waf-alert-100401.png
│   ├── pfsense-logo.png
│   ├── waf-icon.png
│   ├── pfsense-gateway-opt1.png
│   ├── pfsense-suricata-remote-syslog.png
│   ├── pfsense-suricata-firewall-rule.png
│   ├── pfsense-suricata-custom-rules.png
│   ├── purple-lab-ja3-ja4-alerts.png
│   └── purple-lab-suricata-alert-100502.png
└── README.md
```

---

# 🚀 5. Création du cluster KinD HA

Le fichier `kind-config.yaml` définit un cluster multi‑nœuds.

Créer le cluster :

```bash
kind create cluster --config kind-config.yaml
```

Vérifier :

```bash
kubectl get nodes
```

---

# 🌐 6. Installation de l’Ingress NGINX

```bash
kubectl apply -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/main/deploy/static/provider/kind/deploy.yaml
```

Vérification :

```bash
kubectl get pods -n ingress-nginx
kubectl get svc -n ingress-nginx
```

Ce manifeste n'active pas les métriques Prometheus par défaut. Pour que les panels "Latence Ingress
P95" / "Requêtes HTTP (RPS)" du dashboard Grafana affichent des données, il faut les activer et
appliquer le `ServiceMonitor` du repo :

```bash
kubectl -n ingress-nginx patch deployment ingress-nginx-controller --type=json -p='[
  {"op": "add", "path": "/spec/template/spec/containers/0/args/-", "value": "--enable-metrics=true"},
  {"op": "add", "path": "/spec/template/spec/containers/0/ports/-", "value": {"name": "metrics", "containerPort": 10254, "protocol": "TCP"}}
]'
kubectl -n ingress-nginx patch service ingress-nginx-controller --type=json -p='[
  {"op": "add", "path": "/spec/ports/-", "value": {"name": "metrics", "port": 10254, "targetPort": "metrics", "protocol": "TCP"}}
]'
```

ℹ️ Le `ServiceMonitor` lui-même (`ingress-servicemonitor.yaml`) s'applique **après** la section 8 —
son CRD (`monitoring.coreos.com/v1`) est fourni par `kube-prometheus-stack`, pas encore installé à ce
stade. L'appliquer maintenant échoue avec `no matches for kind "ServiceMonitor"`.

⚠️ Le manifeste "kind" ne fixe pas le pod du contrôleur sur le nœud `control-plane` — or c'est le seul
nœud sur lequel `kind-config.yaml` mappe les ports hôte `8080`/`443`. Après un redémarrage/rollout, le
pod peut être replanifié sur un worker et rendre `http://127.0.0.1:8080` inaccessible
(`Connection reset by peer`). Fixer explicitement le nœud :

```bash
kubectl -n ingress-nginx patch deployment ingress-nginx-controller --type=json -p='[
  {"op": "add", "path": "/spec/template/spec/nodeSelector/kubernetes.io~1hostname", "value": "kind-control-plane"}
]'
```

---

# 📦 7. Déploiement des applications v1 et v2

```bash
docker build -t demo:v1 app/v1
kind load docker-image demo:v1 --name kind
kubectl label node kind-control-plane ingress-ready=true
kubectl apply -f manifests/demo-v1.yaml
kubectl get pods -l app=demo-v1

docker build -t demo:v2 app/v2
kind load docker-image demo:v2 --name kind
kubectl apply -f manifests/demo-v2.yaml

kubectl apply -f manifests/ingress.yaml
kubectl apply -f manifests/hpa-demo-v1.yaml
```

---

# 📊 8. Installation du monitoring (kube‑prometheus‑stack)

Ajouter le repo Helm :

```bash
sudo snap install helm --classic
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo add grafana https://grafana.github.io/helm-charts
helm repo update
```

Installer le stack — **le nom de release doit être `monitoring`** (les sections suivantes, et
notamment `svc/monitoring-grafana` en section 10, en dépendent) :

```bash
helm install monitoring prometheus-community/kube-prometheus-stack -n monitoring --create-namespace
```

Vérifier :

```bash
kubectl -n monitoring get pods
```

Une fois tous les pods `Running`, appliquer le `ServiceMonitor` de l'ingress (voir note section 6) :

```bash
kubectl apply -f ingress-servicemonitor.yaml
```

---

# 🔎 9. Installation d'Elasticsearch et Metricbeat

```bash
kubectl apply -f monitoring/elasticsearch.yaml
kubectl apply -f monitoring/metricbeat.yaml
```

Vérifier :

```bash
kubectl -n monitoring get pods -l app=elasticsearch
kubectl -n elastic get pods
```

Metricbeat surveille Elasticsearch lui-même (santé cluster, JVM, index) et renvoie ces métriques dans
Elasticsearch — mais sans source de données Grafana dédiée, ces données restent invisibles. Ajouter la
datasource :

```bash
kubectl apply -f monitoring/elasticsearch-datasource.yaml
```

⚠️ Ne pas fixer de `uid` explicite sur cette datasource dans le manifeste — un `uid` correspondant au nom
du type (`elasticsearch`) fait échouer le provisioning Grafana (`Datasource provisioning error: data
source not found`). Laisser Grafana en générer un automatiquement.

Le dashboard **"Elasticsearch – Cluster Health"** (`grafana/elasticsearch-dashboard.json`, importé par
`deploy-grafana.sh`) affiche : documents et taille de l'index au niveau cluster, utilisation JVM heap et
CPU du nœud.

<p align="center">
  <img src="screenshots/elasticsearch.png" width="90%" alt="Dashboard Elasticsearch Cluster Health" />
  <br/>
  <sub>Dashboard Elasticsearch Cluster Health</sub>
  <br/><br/>
</p>

### 🔹 Accès direct à l'API Elasticsearch

En plus du dashboard Grafana ci-dessus, l'API REST d'Elasticsearch est interrogeable directement via
port-forward — utile pour une vérification rapide sans passer par Grafana :

```bash
kubectl -n monitoring port-forward --address 127.0.0.1 svc/elasticsearch 9200:9200
```

Puis :

```bash
curl http://127.0.0.1:9200/_cluster/health?pretty   # santé du cluster
curl http://127.0.0.1:9200/_cat/indices?v           # liste des index et leur taille
```

⚠️ La sécurité d'Elasticsearch est **désactivée** dans ce lab (`xpack.security.enabled: "false"` dans
`monitoring/elasticsearch.yaml`) : l'API n'exige aucun mot de passe et permet de lire comme de
supprimer des index. Garder ce tunnel sur `127.0.0.1` — ne pas utiliser `--address 0.0.0.0` pour
celui-ci. Si le navigateur Windows n'y accède pas, voir la vérification des ports réservés en
section 10.

Le statut `yellow` est normal et attendu ici — un cluster à un seul nœud ne peut jamais assigner ses
shards de réplique (qui nécessitent un second nœud), `green` n'est donc pas atteignable dans cette
configuration.

---

# 📈 10. Accès à Grafana

Le port hôte `8080` est déjà réservé par `kind-config.yaml` pour l'ingress (voir section 5) — utiliser
un autre port local pour Grafana, par exemple `8081` :

```bash
kubectl -n monitoring port-forward --address 127.0.0.1 svc/monitoring-grafana 8081:80
curl http://127.0.0.1:8081
```

⚠️ **Sous WSL + VS Code (Remote-WSL)** : `http://127.0.0.1:8081` peut rester inaccessible depuis le
navigateur Windows (`ERR_CONNECTION_REFUSED`) même si `curl` réussit *depuis WSL* et que le port
apparaît "vert" dans l'onglet **PORTS** de VS Code. **Première vérification :** le port local
n'est-il pas dans une plage **réservée par Windows** ? Le relais localhost WSL→Windows ne peut pas
ouvrir un port réservé. Ces plages sont réattribuées par Windows au fil des démarrages :

```powershell
netsh interface ipv4 show excludedportrange protocol=tcp
```

Si le port figure dans une plage (par exemple `8443` peut tomber dans `8399–8498`), en choisir un
autre hors de toutes les plages — ex. `10443:443` pour Wazuh, voir section 12 — et adapter l'URL.

**Solution de repli** si le port est libre mais que le relais ne suit toujours pas un port-forward
lancé en arrière-plan :

```bash
# 1. Relancer le port-forward en écoutant sur toutes les interfaces, pas juste 127.0.0.1
kubectl -n monitoring port-forward --address 0.0.0.0 svc/monitoring-grafana 8081:80

# 2. Récupérer l'IP de la VM WSL (change à CHAQUE redémarrage de WSL, donc à revérifier à chaque
#    session — ne jamais la coder en dur, cf. le piège équivalent avec l'IP EC2 en TP7)
hostname -I
```

Puis ouvrir `http://<IP-WSL>:8081` (ex. `http://172.24.188.82:8081`) depuis le navigateur Windows.
⚠️ Ceci écoute sur toutes les interfaces du VM WSL, pas seulement en local. Selon le mode réseau de
WSL2 (en NAT, l'IP WSL n'est en principe joignable que depuis la machine hôte), d'autres appareils
peuvent y accéder tant que le port-forward tourne — à ne faire que temporairement, et à arrêter
(`Ctrl+C` / `kill`) une fois la vérification terminée. À éviter pour Elasticsearch (sans
authentification, section 9) et pour Wazuh tant que ses identifiants de démonstration n'ont pas été
changés (section 12).

Identifiants par défaut :

- User : **admin**
- Password :
  ```bash
  kubectl -n monitoring get secret monitoring-grafana -o jsonpath="{.data.admin-password}" | base64 -d ; echo
  ```

<p align="center">
  <img src="screenshots/grafana-home.png" width="90%" alt="Page d'accueil Grafana après connexion" />
  <br/>
  <sub>Page d'accueil Grafana après connexion</sub>
  <br/><br/>
</p>

### 🔒 Accès par Ingress (HTTPS + authentification)

Alternative aux `port-forward` (qui tombent dès que la session ou le pod change) : Grafana, Wazuh et
Elasticsearch sont exposés derrière l'ingress-nginx du lab, en HTTPS.

```bash
./scripts/deploy-ingress.sh
```

| Service | URL | Protection |
|---|---|---|
| Grafana | `https://grafana.localhost` | login Grafana |
| Wazuh | `https://wazuh.localhost` | SSO Okta (oauth2-proxy), puis login Wazuh |
| Elasticsearch | `https://es.localhost` | authentification basique |

- Le script génère un certificat TLS auto-signé (`ingress-certs/`, non commité — avertissement
  navigateur attendu) et un mot de passe aléatoire pour l'authentification basique (identifiant
  `labuser`), **affiché une seule fois** : seul son hash est stocké dans le cluster (Secret
  `ingress-basic-auth`). Mot de passe perdu ou oublié ? Il n'est pas récupérable (seul le hash est
  stocké) : `./scripts/deploy-ingress.sh --rotate` en génère un nouveau (affiché une seule fois).
- Les noms `*.localhost` sont censés être résolus vers la machine locale nativement par les
  navigateurs (RFC 6761), mais ce n'est pas fiable partout : sous Windows (y compris avec WSL +
  Docker Desktop), il faut souvent les ajouter explicitement au fichier hosts
  (`C:\Windows\System32\drivers\etc\hosts`, édition en administrateur) :
  ```
  127.0.0.1 grafana.localhost
  127.0.0.1 wazuh.localhost
  127.0.0.1 es.localhost
  ```
  Ils passent par le port `443` publié par `kind-config.yaml` ; `http://` (port `8080`) redirige
  vers HTTPS.
- L'authentification basique protège Elasticsearch (sans sécurité native dans ce lab). Elle convient à
  une API, pas à une interface web qui gère sa propre session : Wazuh est donc protégé par un SSO à
  cookie (Okta, voir ci-dessous) et Grafana garde son propre login.
- ⚠️ Par défaut, kind publie les ports du nœud sur toutes les interfaces de la machine (`0.0.0.0`) :
  `kind-config.yaml` les restreint à `127.0.0.1` pour tout cluster créé à partir de ce fichier.

### 🔐 SSO Okta devant le dashboard Wazuh

Le dashboard Wazuh n'a que des identifiants de démonstration (section 12), donc deux couches Okta
protègent l'accès : `oauth2-proxy` + l'ingress-nginx (`auth-url`) filtrent d'abord au niveau réseau,
puis le Wazuh Dashboard lui-même (plugin `opensearch-security`) fait sa propre authentification OIDC
auprès du même tenant Okta — SSO unique, sans second écran de login interne à remplir.

```
navigateur → Ingress + oauth2-proxy (Okta, OIDC) → Wazuh Dashboard (OIDC natif, même tenant Okta) → dashboard
```

**1. Application Okta** (Applications → *Create App Integration* → **OIDC** → **Web Application**) :

- Grant type : *Authorization Code*
- Sign-in redirect URIs : `https://wazuh.localhost/oauth2/callback` (oauth2-proxy) **et**
  `https://wazuh.localhost/auth/openid/login` (callback OIDC natif du Wazuh Dashboard lui-même, pour
  supprimer le second écran de login interne — voir ci-dessous)
- **Ne pas** cocher "Exiger PKCE" : oauth2-proxy envoie déjà un PKCE `S256` de lui-même (donc pas
  besoin de l'imposer), et le client OIDC intégré au Wazuh Dashboard (plugin `opensearch-security`)
  ne sait pas en envoyer — avec la case cochée, Okta renvoie une erreur 400 `invalid_request`
  ("L'application exige la vérification du code PKCE") sur son flux.
- Laisser **Federation Broker Mode désactivé** (sinon tous les utilisateurs du tenant sont autorisés)
  et affecter uniquement les comptes autorisés à ouvrir Wazuh (onglet *Affectations*).

<p align="center">
  <img src="screenshots/okta-app.png" width="60%" alt="Application Okta wazuh-lab-oauth2-proxy, active" />
  <br/>
  <sub>Application Okta wazuh-lab-oauth2-proxy, active</sub>
  <br/><br/>
</p>
<p align="center">
  <img src="screenshots/okta-redirect-uris.png" width="60%" alt="Les deux Sign-in redirect URIs (oauth2-proxy et OIDC natif du Dashboard) configurées sur l'app Okta" />
  <br/>
  <sub>Les deux Sign-in redirect URIs (oauth2-proxy et OIDC natif du Dashboard) configurées sur l'app Okta</sub>
  <br/><br/>
</p>

**2. Déploiement** (après `deploy-ingress.sh`) :

```bash
OKTA_ISSUER=https://<ton-tenant>.okta.com \
OKTA_CLIENT_ID=<client-id> \
./scripts/deploy-oauth2-proxy.sh
```

Le client secret est demandé sans écho ; il est stocké uniquement dans un Secret Kubernetes
(`oauth2-proxy`), jamais dans un fichier. L'issuer est celui du serveur d'autorisation de
l'organisation Okta, qui ne demande aucune politique d'accès supplémentaire.

<p align="center">
  <img src="screenshots/okta-deploy.png" width="70%" alt="Sortie de deploy-oauth2-proxy.sh (tenant et client ID masqués)" />
  <br/>
  <sub>Sortie de deploy-oauth2-proxy.sh (tenant et client ID masqués)</sub>
  <br/><br/>
</p>

- La session dure **3 heures** (`--cookie-expire=3h` dans `manifests/oauth2-proxy.yaml`) ; au-delà,
  Okta est de nouveau sollicité (ses propres facteurs ne sont redemandés que selon la politique
  d'authentification de l'application Okta).
- Pour repartir sans session et revoir la connexion Okta : `https://wazuh.localhost/oauth2/sign_out`
  ou une fenêtre privée.
- Observé avec **Brave** en navigation privée : au premier retour d'Okta, le navigateur peut ne pas
  renvoyer le cookie de départ et oauth2-proxy répond `403 … Unable to find a valid CSRF token`.
  Cliquer sur *Connexion* suffit ; le parcours complet passe directement avec Edge.

**3. OIDC natif du Wazuh Dashboard** (supprime le second login, réutilise la même app Okta) :

Fichiers concernés : `wazuh/indexer_stack/wazuh-indexer/indexer_conf/config.yml` (domaine
d'authentification `openid_auth_domain`, ajouté en plus de `basic_internal_auth_domain` gardé comme
secours si l'OIDC est mal configuré ; `subject_key: sub` — l'identifiant opaque interne Okta, pas
l'email, pour ne mettre aucune donnée personnelle dans ce repo public), `.../roles_mapping.yml`
(mappe ce `sub` Okta de chaque personne autorisée au rôle `all_access` — récupérable dans la console
Okta via *Directory → People → profil*, à la fin de l'URL) et `opensearch_dashboards.yml`
(`opensearch_security.auth.type: "openid"` + issuer/client-id/redirect).

- Le client secret Okta n'est jamais dans un fichier ou un ConfigMap : il est injecté dans le
  **keystore interne** d'OpenSearch Dashboards au démarrage du pod (clé
  `opensearch_security.openid.client_secret`), via la variable d'environnement `OIDC_CLIENT_SECRET`
  sourcée du Secret Kubernetes `wazuh-dashboard-openid` (`command`/`args` du déploiement, voir
  `dashboard-deploy.yaml`).
- `config.yml` et `roles_mapping.yml` ne sont pas pris en compte par un simple redémarrage du pod
  indexer : il faut les pousser dans l'index de sécurité avec `securityadmin.sh` (voir
  `SECURITY_ADMIN_TESTS.md` du plugin) :
  ```bash
  kubectl exec -n wazuh wazuh-indexer-0 -- bash -c '
    export JAVA_HOME=/usr/share/wazuh-indexer/jdk
    export PATH="$JAVA_HOME/bin:$PATH"
    bash /usr/share/wazuh-indexer/plugins/opensearch-security/tools/securityadmin.sh \
      -cd /usr/share/wazuh-indexer/config/opensearch-security \
      -icl -nhnv --accept-red-cluster \
      -cacert /usr/share/wazuh-indexer/config/certs/root-ca.pem \
      -cert /usr/share/wazuh-indexer/config/certs/admin.pem \
      -key /usr/share/wazuh-indexer/config/certs/admin-key.pem \
      -h localhost -p 9200
  '
  ```
  `--accept-red-cluster` est nécessaire ici car l'indexer de ce lab tourne en 1 nœud sur 3 configurés
  (shards de réplica non assignés, sans impact fonctionnel).
- Même app Okta que oauth2-proxy, callback différent : voir le 2ᵉ redirect URI
  (`/auth/openid/login`) et la case **PKCE à ne pas cocher** ci-dessus — point de blocage réel
  rencontré (erreur 400 `invalid_request` tant que PKCE était exigé).

### 🔹 Dashboards inclus automatiquement

- Kubernetes / Compute Resources
- Kubernetes / Networking
- Node Exporter
- Prometheus Overview
- Grafana Overview

---

# 🛠️ 11. Dashboard personnalisé (Cluster Overview)

> Une fois importé (voir "Automatiser les dashboards" ci-dessous), il apparaît dans Grafana sous le
> titre **"Kubernetes – HA Overview (advanced + alerts)"** (uid `k8s_ha_overview`) — pas littéralement
> "Cluster Overview", qui n'est que le nom descriptif utilisé dans ce README. Accès direct :
> `http://127.0.0.1:8081/d/k8s_ha_overview`.

Il inclut :

- CPU cluster
- RAM cluster
- CPU par node
- RAM par node
- Pods par node
- Latence Ingress P95
- Requêtes HTTP

<p align="center">
  <img src="screenshots/alert-rule.png" width="90%" alt="Règles d'alerte Grafana" />
  <br/>
  <sub>Règles d'alerte Grafana</sub>
  <br/><br/>
</p>
<p align="center"><i>Règles d'alerte actives (dont les 4 règles custom du repo, section suivante) avec leur état en direct.</i></p>

### 🔹 Automatiser les dashboards

Fichiers concernés : `grafana/` (dashboards, alertes, contact points, notification policies),
`scripts/deploy-grafana.sh` et `.github/workflows/grafana-deploy.yml` — voir l'arborescence complète en
section 4.

Pour déployer le script Bash afin d'automatiser les dashboards (nécessite une clé API Grafana et une
adresse email de notification — `contact-points/email.json` utilise `${ALERT_EMAIL}`) :
```bash
chmod +x scripts/deploy-grafana.sh
export GRAFANA_URL="http://127.0.0.1:8081"   # doit correspondre au port du port-forward (section 10)
export API_KEY="ta-cle-api-grafana"
export ALERT_EMAIL="ton-email@exemple.com"
./scripts/deploy-grafana.sh
```

La clé API s'obtient dans Grafana → **Administration → Users and access → Service accounts** →
*Add service account* (rôle Admin) → *Add service account token*.

⚠️ Les 4 règles d'alerte (`grafana/alerts/*.json`) pointent vers un dossier `cluster-alerts` (`Cluster
Alerts`) que le script crée automatiquement avant de les provisionner. Ne pas repointer ces règles vers
le dossier `"general"` : c'est un UID réservé par Grafana (impossible d'y créer un vrai objet dossier),
et l'API `ruler` refuse alors l'accès en lecture (`403 access denied to folder`) — bug rencontré et
corrigé une première fois sur ce repo, silencieux tant que personne n'ouvre la page des règles. De même,
le champ de seuil des expressions `type: threshold` doit être `"conditions": [{"evaluator": {"type":
"gt", "params": [...]}}]` — l'ancien format `"thresholds": [{"value": ..., "color": ...}]` est accepté
à la création (aucune erreur du provisioning) mais fait échouer l'évaluation en silence au runtime
(`[sse.parseError] failed to parse expression [C]: threshold expression requires exactly one
condition` dans les logs du pod `monitoring-grafana`).

---

# 🛡️ 12. Installation de Wazuh (SIEM)

Wazuh apporte un SIEM (détection d'événements de sécurité, FIM, analyse de logs) en complément du
stack d'observabilité des sections précédentes. Il tourne dans son propre namespace (`wazuh`) et son
propre cluster d'indexation (**wazuh-indexer**, un fork d'OpenSearch) — indépendant de
l'Elasticsearch de la section 9, ils ne partagent aucune donnée.

Les manifests sont vendorisés depuis le dépôt officiel
[wazuh/wazuh-kubernetes](https://github.com/wazuh/wazuh-kubernetes) (à l'origine tag `v4.14.7`,
images bump manuellement vers `4.14.11`) dans `wazuh/`.
`wazuh-envs/kind-env/` est un overlay Kustomize ajouté pour ce lab : il remplace le provisioner de
stockage par `rancher.io/local-path` (celui déjà présent sur KinD, à la place de
`microk8s.io/hostpath` utilisé par l'overlay officiel `local-env`) et réduit l'empreinte à 1 réplique
par composant (indexer, manager worker) — suffisant pour une démo single-node et beaucoup plus léger
que le déploiement HA par défaut (3 indexers + 2 workers).

⚠️ **Toujours déployer via `kubectl apply -k wazuh-envs/kind-env`**, jamais `kubectl apply -f` sur un
manifest de `wazuh/` pris isolément : les noms de ConfigMap/Secret référencés dans les manifests
(`wazuh-conf`, `indexer-certs`...) sont réécrits avec un suffixe de hash par le `configMapGenerator`/
`secretGenerator` de Kustomize. Un apply direct sans Kustomize référence les noms non-hashés, qui
n'existent pas dans le cluster → `FailedMount` et pods bloqués en `ContainerCreating` (rencontré en
tentant de bumper juste les tags d'image avec `-f`).

⚠️ Les managers (master/worker) sont limités à **512 Mi de RAM par défaut dans les manifests
vendorisés** — suffisant pour 4.14.7, mais le module `vulnerability-scanner` introduit depuis décompresse
une base CVE qui dépasse cette limite sur 4.14.10+ et déclenche un **OOM kill en boucle** (visible dans
`dmesg` : `Memory cgroup out of memory`, et `exitCode: 137` sur le pod). Remonté à **1 Gi** dans
`wazuh-master-sts.yaml`/`wazuh-worker-sts.yaml` de ce repo.

⚠️ Les certificats TLS (`wazuh/certs/`) ne sont **pas commités** — ce sont des clés privées générées
localement à partir des scripts `generate_certs.sh` fournis par Wazuh. Le script de déploiement les
génère automatiquement s'ils sont absents.

```bash
chmod +x scripts/deploy-wazuh.sh
./scripts/deploy-wazuh.sh
```

Le script génère les certificats, applique l'overlay (`kubectl apply -k wazuh-envs/kind-env`) et
attend que les 4 pods (indexer, manager master, manager worker, dashboard) soient prêts — compter
plusieurs minutes, le démarrage de l'indexer (JVM OpenSearch) est le plus long.

Vérifier :

```bash
kubectl -n wazuh get pods
```

### 🔹 Accès au dashboard

```bash
kubectl -n wazuh port-forward --address 127.0.0.1 svc/dashboard 8443:443
```

Ouvrir `https://127.0.0.1:8443` (avertissement certificat auto-signé attendu, à accepter).

⚠️ Si le navigateur Windows renvoie `ERR_CONNECTION_REFUSED` malgré un port-forward actif — problème
courant sous WSL + VS Code — le port `8443` est peut-être dans une plage réservée par Windows :
vérifier avec la commande `netsh` de la section 10 et, si besoin, utiliser un autre port local :

```bash
kubectl -n wazuh port-forward --address 127.0.0.1 svc/dashboard 10443:443
```

puis ouvrir `https://127.0.0.1:10443`. La solution de repli (`--address 0.0.0.0` + IP WSL) reste
détaillée en section 10, mais est déconseillée ici tant que les identifiants de démonstration
ci-dessous n'ont pas été changés.

Identifiants par défaut (démo officielle Wazuh, communs indexer + dashboard) :

- User : **admin**
- Password : **SecretPassword**

⚠️ Ce sont les identifiants de démonstration publiés tels quels dans le dépôt officiel
`wazuh-kubernetes` (`wazuh/secrets/`) — à changer avant toute exposition au-delà de ce lab local (via
`wazuh/secrets/indexer-cred-secret.yaml` et `wazuh/wazuh_managers/wazuh_conf/` pour l'API manager).
Via l'Ingress (`https://wazuh.localhost`, section 10), une connexion Okta est exigée avant d'atteindre ce login.

<p align="center">
  <img src="screenshots/wazuh-dashboard.png" width="90%" alt="Dashboard Wazuh" />
  <br/>
  <sub>Dashboard Wazuh</sub>
  <br/><br/>
</p>

### 🔹 Limitation connue : statut "Offline" sur la page Server APIs

Le badge de statut peut afficher **Offline** dans l'onglet *Server APIs* du dashboard alors que
l'API du manager répond correctement, surtout juste après un déploiement ou une reconstruction
complète du cluster (indexer, managers, Prometheus et Metricbeat démarrent tous à froid en même
temps). Cause : sous une pile réseau virtualisée chargée (WSL2, Docker Desktop, KinD), le premier
appel du dashboard vers l'API du manager (port `55000`) subit occasionnellement des ré-essais TLS
avant d'aboutir, ce qui peut prendre jusqu'à 1 à 2 minutes dans ce cas, largement au-delà du délai
que l'interface attend avant d'afficher Offline (~8 s). L'appel finit par réussir côté backend
(confirmé dans `kubectl -n wazuh logs deploy/wazuh-dashboard`, requêtes `check-api` en `200` après ce
délai) ; ce n'est donc pas un défaut de configuration ni un problème de credentials, juste un
décalage de timeout côté interface sous ces contraintes réseau. Sans impact sur les données déjà
indexées (alertes, FIM, etc.), uniquement sur ce badge de statut : patienter puis cliquer sur *Check
connection* fait repasser le badge à Online.

### 🔹 Agent Windows sur le contrôleur de domaine : alerte « RDP hors bastion »

Le bastion d'administration d'[IAM-JIT-PAM](https://github.com/Anne-LaureS/IAM-JIT-PAM/tree/main/bastion-lab)
(Apache Guacamole) est le seul chemin prévu pour administrer le contrôleur de domaine du lab
(DC1) : il ouvre les sessions RDP avec un compte dédié, `adm-bastion-dc`, dont le mot de passe est
injecté depuis le coffre et change après chaque session. Les comptes de secours (`Administrateur`,
`kamenjah`) gardent pourtant un accès RDP direct. Wazuh signale en temps réel chaque session qui
contourne le bastion : un agent sur DC1 envoie le journal Sécurité, et trois règles locales
([`local_rules.xml`](wazuh/wazuh_managers/wazuh_conf/local_rules.xml)) classent les ouvertures de
session RDP (type 10) :

| Règle | Niveau | Évènement |
|---|---|---|
| 100200 | 3 | session RDP ouverte par `adm-bastion-dc` : attendue, tracée |
| 100201 | **12** | session RDP ouverte par **tout autre compte** : contournement du bastion (MITRE T1021.001) |
| 100202 | 10 | ouverture de session RDP refusée (4625) : tentative de contournement, avec le motif du refus |

**Rattachement aux règles Wazuh.** Une ouverture de session réussie (4624) suit la chaîne
`60106 → 92651` (session à distance), puis `92653` (RDP), ou `92652` (NTLM) puis `92657` (NTLM avec
poste nommé). Wazuh examine les règles enfants **de la plus haute à la plus basse** : rattachées à la
seule `92653`, les règles du bastion n'auraient jamais vu une session authentifiée en NTLM, et une
session normale du bastion aurait été signalée « pass-the-hash possible » par `92657`. Elles sont
donc rattachées aux trois.

**Déploiement.** Le fichier fait partie de la ConfigMap `wazuh-conf` et il est monté dans le manager
master (`/wazuh-config-mount/etc/rules/`), recopié à chaque démarrage ; le cluster Wazuh le
synchronise vers le worker, qui analyse les évènements des agents. `kubectl apply -k
wazuh-envs/kind-env` suffit.

**Test des règles.** `wazuh-logtest` ne convient pas : il ne passe pas par le décodeur interne des
journaux Windows (l'agent envoie l'évènement au format XML de Windows, décodé par le manager). Le
script [`scripts/test-wazuh-rules.sh`](scripts/test-wazuh-rules.sh) envoie donc chaque évènement de
[`wazuh/tests/`](wazuh/tests/) (un fichier par famille de règles) au moteur d'analyse comme le
ferait un agent, et vérifie la règle déclenchée :

```text
== bastion-rdp-events.txt
OK    4624 adm-bastion-dc, ouverture de session type 10   attendu 100200  obtenu 100200
OK    4624 adm-bastion-dc, ouverture de session type 10   attendu 100200  obtenu 100200   (NTLM)
OK    4624 kamenjah, ouverture de session type 10         attendu 100201  obtenu 100201
OK    4624 Administrateur, ouverture de session type 10   attendu 100201  obtenu 100201   (NTLM)
OK    4625 adm-mfabre, ouverture de session type 10       attendu 100202  obtenu 100202
OK    4624 kamenjah, ouverture de session type 3          attendu aucune  obtenu aucune
== privileged-groups-events.txt
OK    4728 svc-jit-pam -> PAM-Privileged-Test             attendu 100210  obtenu 100210
OK    4728 Administrateur -> PAM-Privileged-Test          attendu 100211  obtenu 100211
OK    4732 kamenjah -> CoreBanking-Admin                  attendu 100211  obtenu 100211
OK    4756 Administrateur -> Paiements-Admin              attendu 100211  obtenu 100211
OK    4728 Administrateur -> Admins du domaine            attendu 100212  obtenu 100212
OK    4732 svc-jit-pam -> Administrateurs                 attendu 100212  obtenu 100212
OK    4728 Administrateur -> RH-Standard                  attendu aucune  obtenu aucune
OK    4729 svc-jit-pam -> PAM-Privileged-Test             attendu aucune  obtenu aucune
0 échec(s)
```

Ces évènements de test produisent de vraies alertes, rattachées à l'agent du manager
(`wazuh-manager-master-0`) : filtrer sur `agent.name:DC1` pour ne voir que celles du contrôleur.

**Raccorder DC1.** Le cluster KinD n'est publié que sur la machine locale ; la VM DC1 est sur le
réseau VMware `192.168.10.0/24`, où le poste a l'adresse `192.168.10.1`. Le `kubectl` de Windows
(celui de Docker Desktop, avec le kubeconfig de `kind get kubeconfig`, serveur `127.0.0.1`) publie
l'enregistrement (1515) et la réception des évènements (1514) sur cette seule adresse :

```powershell
kubectl -n wazuh port-forward --address 192.168.10.1 svc/wazuh 1515:1515
kubectl -n wazuh port-forward --address 192.168.10.1 svc/wazuh-workers 1514:1514

# Pare-feu Windows (PowerShell administrateur) : DC1, et lui seul
New-NetFirewallRule -DisplayName 'Wazuh - agent DC1 (lab)' -Direction Inbound -Protocol TCP `
  -LocalAddress 192.168.10.1 -LocalPort 1514,1515 -RemoteAddress 192.168.10.29 -Action Allow -Profile Any
```

⚠️ Si Windows a proposé « Autoriser l'accès ? » pour `kubectl.exe` au premier `port-forward` et que
la fenêtre a été fermée sans accepter, il crée des règles de **blocage** pour ce programme, qui
l'emportent sur toute autorisation : DC1 répond au ping mais `Test-NetConnection 192.168.10.1 -Port
1515` échoue. Les retirer (PowerShell administrateur) :

```powershell
Get-NetFirewallApplicationFilter -Program '*kubectl.exe' | Get-NetFirewallRule | ? Action -eq 'Block' | Remove-NetFirewallRule
```

Sur DC1 (PowerShell administrateur), agent de même version que le manager :

```powershell
Invoke-WebRequest -Uri https://packages.wazuh.com/4.x/windows/wazuh-agent-4.14.11-1.msi -OutFile $env:TEMP\wazuh-agent.msi
msiexec.exe /i $env:TEMP\wazuh-agent.msi /q WAZUH_MANAGER='192.168.10.1' WAZUH_REGISTRATION_PASSWORD='password' WAZUH_AGENT_NAME='DC1'
NET START WazuhSvc
```

**Résultat.** Session RDP directe avec `SOCIETY\Administrateur` depuis le poste : l'alerte 100201
(niveau 12) arrive dans le dashboard quelques secondes après l'ouverture de session, traitée par le
worker et indexée (*Threat Hunting*, `rule.groups:bastion_bypass and agent.name:DC1`) :

<p align="center">
  <img src="screenshots/wazuh-alerte-rdp-hors-bastion.png" width="90%" alt="Alerte Wazuh RDP hors bastion : agent DC1, compte Administrateur, depuis 192.168.10.1" />
  <br/>
  <sub>Alerte Wazuh RDP hors bastion : agent DC1, compte Administrateur, depuis 192.168.10.1</sub>
  <br/><br/>
</p>

Détail de l'alerte : règle 100201, niveau 12, groupe `bastion_bypass`, MITRE T1021.001 (Remote Desktop
Protocol, tactique *Lateral Movement*), source `EventChannel`, traitée par le worker.

<p align="center">
  <img src="screenshots/wazuh-alerte-rdp-regle.png" width="75%" alt="Détail de l'alerte : règle 100201, niveau 12, MITRE T1021.001" />
  <br/>
  <sub>Détail de l'alerte : règle 100201, niveau 12, MITRE T1021.001</sub>
  <br/><br/>
</p>

**Limites du lab.**

- Les `port-forward` tombent dès que la session `kubectl` s'arrête ou que le pod redémarre : l'agent
  met alors ses évènements en file d'attente et les renvoie à la reconnexion. En production, le
  manager aurait une adresse stable (Service `LoadBalancer` ou nœud dédié).
- Le mot de passe d'enregistrement des agents est celui des manifests officiels (`password`, dans
  `wazuh/secrets/wazuh-authd-pass-secret.yaml`), comme les autres secrets de démonstration de ce
  lab : le pare-feu limite l'enregistrement à DC1. À changer avant toute autre exposition.
- La règle protège le RDP. Une administration par d'autres voies (PowerShell à distance, WMI,
  console de la VM) n'est pas couverte par ces trois règles.

### 🔹 Attribution des privilèges : alerte « privilège accordé hors JIT »

Même logique pour les groupes à privilège. Le JIT d'IAM-JIT-PAM écrit dans l'annuaire avec son
propre compte de service, `svc-jit-pam`, qui n'a que le droit de modifier les membres des groupes
qu'il gère. Un ajout dans un groupe à privilège par un autre compte contourne le JIT : pas de
durée, pas d'approbateur, pas de révocation automatique.

| Règle | Niveau | Évènement (4728, 4732 ou 4756 : membre ajouté à un groupe global, local ou universel) |
|---|---|---|
| 100210 | 3 | ajout à un groupe `PAM-*` ou `*-Admin` par `svc-jit-pam` : accès JIT, tracé |
| 100211 | **12** | même ajout par tout autre compte : privilège accordé hors JIT (MITRE T1098) |
| 100212 | **14** | ajout à un groupe de niveau 0, reconnu par son SID (Administrateurs `S-1-5-32-544`, Admins du domaine `-512`, du schéma `-518`, de l'entreprise `-519`), par qui que ce soit |

Les groupes de niveau 0 ont déjà des règles intégrées de niveau 12 (« Domain Admins Group Changed »…),
qui ne disent pas qui a ajouté qui. La règle 100212 s'y rattache aussi, avec un message explicite.
Les SID rendent la règle indépendante de la langue de Windows (Admins du domaine / Domain Admins).

**Résultat sur le lab**, à la même seconde : un accès JIT normal (`adm-mfabre`, accordé par
`svc-jit-pam`) donne la trace 100210 ; un ajout manuel au même groupe par `Administrateur` donne
l'alerte 100211 de niveau 12 :

```text
4728 | règle 100211 niveau 12 | Privilège accordé hors JIT : CN=Christophe Bonnin (adm-cbonnin),OU=Admins,DC=society,DC=local ajouté à SOCIETY\PAM-Privileged-Test par SOCIETY\Administrateur
4728 | règle 100210 niveau 3  | Accès JIT : CN=Mathieu Fabre (adm-mfabre),OU=Admins,DC=society,DC=local ajouté à PAM-Privileged-Test par svc-jit-pam
```

<p align="center">
  <img src="screenshots/wazuh-alerte-hors-jit.png" width="90%" alt="Alertes Wazuh de DC1 : ajout par Administrateur (hors JIT) et par svc-jit-pam (JIT)" />
  <br/>
  <sub>Alertes Wazuh de DC1 : ajout par Administrateur (hors JIT) et par svc-jit-pam (JIT)</sub>
  <br/><br/>
</p>

### 🔹 Journal système Okta : ce qui affaiblit l'authentification ou élargit les droits

Le SIEM voit maintenant les deux portes d'entrée du lab : l'annuaire (agent de DC1) et Okta (journal
système, *System Log API*). Une couleur par dépôt :

```mermaid
%%{init: {"flowchart":{"wrappingWidth":220}}}%%
flowchart TB
  T["🔑 <b>Okta-SSO-Debug-Lab</b><br/>organisation Okta : SSO de midPoint,<br/>du bastion et de Wazuh"]:::okta
  B["⏱️ <b>IAM-JIT-PAM</b><br/>bastion (adm-bastion-dc),<br/>juste-à-temps (svc-jit-pam)"]:::pam
  REG["🔁 <b>IAM-Access-Recertification</b><br/>registre : wazuh-okta-logs,<br/>propriétaire, droits"]:::rec
  L["🔑 Journal système Okta<br/>/api/v1/logs"]:::okta
  DC["⏱️ DC1 + agent Wazuh<br/>4624, 4625, 4728…"]:::pam
  S[("☸️ Secret Kubernetes okta-system-log<br/>clé privée de wazuh-okta-logs")]:::k8s
  C["☸️ <b>Collecteur okta-system-log.py</b><br/>chaque minute, curseur « next »"]:::k8s
  M["☸️ <b>Manager Wazuh</b><br/>règles 1002xx annuaire · 1003xx Okta"]:::k8s
  D["☸️ Indexer + dashboard<br/>SSO Okta"]:::k8s
  T --> L
  B --> DC
  L -- "OAuth 2.0, okta.logs.read,<br/>jeton d'une heure" --> C
  S -. "private_key_jwt" .-> C
  REG -. "revue des identités<br/>non humaines" .-> C
  C --> M
  DC -- "agent, port 1514" --> M
  M --> D
  classDef risk fill:#fee2e2,stroke:#dc2626,stroke-width:2px,color:#7f1d1d
  classDef value fill:#ffffff,stroke:#1f2328,stroke-width:2px,color:#1f2328
  classDef ad fill:#ffffff,stroke:#8c959f,stroke-dasharray:4 3,color:#1f2328
  classDef aud fill:#ccfbf1,stroke:#0d9488,stroke-width:2px,color:#1f2328
  classDef rec fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#1f2328
  classDef jml fill:#fef9c3,stroke:#ca8a04,stroke-width:2px,color:#1f2328
  classDef pam fill:#ffedd5,stroke:#ea580c,stroke-width:2px,color:#1f2328
  classDef okta fill:#dbeafe,stroke:#2563eb,stroke-width:2px,color:#1f2328
  classDef bind fill:#fce7f3,stroke:#db2777,stroke-width:2px,color:#1f2328
  classDef k8s fill:#ede9fe,stroke:#7c3aed,stroke-width:2px,color:#1f2328
  classDef gov fill:#e2e8f0,stroke:#475569,stroke-width:2px,color:#1f2328
```

**Collecte.** [`okta-system-log.py`](wazuh/wazuh_managers/okta/okta-system-log.py) tourne dans le
master, lancé chaque minute par le module `command` de Wazuh ([`master.conf`](wazuh/wazuh_managers/wazuh_conf/master.conf)).
Il lit les nouveaux évènements et les écrit en JSON, une ligne par évènement, dans un fichier que
Wazuh lit comme un journal (`localfile`, format `json`).
- **Identité :** une application de service dédiée, `wazuh-okta-logs`. Elle n'a que
  l'autorisation `okta.logs.read` et le rôle Read-Only Administrator, et se connecte par
  `client_credentials` + `private_key_jwt` avec un jeton d'une heure. Ce n'est pas celle des scripts
  en lecture ([`iam-lab-lecture`](https://github.com/Anne-LaureS/Okta-SSO-Debug-Lab/tree/main/api-oauth)) :
  une identité par usage. Si le SIEM était compromis, sa clé ne permettrait que de lire le journal.
- **Clé :** elle reste dans le Secret Kubernetes `okta-system-log`, jamais dans le dépôt.
- **Reprise :** le collecteur suit le lien `next` d'Okta, conservé d'un passage à l'autre. Rien n'est
  relu, rien n'est perdu.
- **Pannes :** une panne (jeton refusé, Okta injoignable) produit une alerte, rappelée toutes les
  heures tant qu'elle dure.
- **Champs transmis :** un sous-ensemble fixe de l'évènement, tous textuels (type, message, résultat, acteur, IP,
  navigateur, lieu, cibles). L'évènement brut ne convient pas : selon son type, un même champ y est tantôt un objet,
  tantôt une valeur (`device`, `client.userAgent`…). L'indexer fige le type au premier document reçu, puis rejette
  les autres. Au premier déploiement, **414 alertes réelles ont été refusées** : produites par le manager, jamais
  visibles dans le dashboard, alors que les évènements de test passaient. Le journal collecté a été réinjecté sous
  sa forme réduite : 0 refus depuis. L'évènement complet reste consultable dans Okta, par son `uuid`.

```bash
scripts/deploy-okta-system-log.sh cle                      # clé : privée dans le Secret, publique (JWK) affichée
# Okta : Applications > API Services « wazuh-okta-logs », clé publique, DPoP décoché,
#        autorisation okta.logs.read, rôle Read-Only Administrator
scripts/deploy-okta-system-log.sh config <organisation>.okta.com <client_id>
```

| Règle | Niveau | Évènement Okta |
|---|---|---|
| 100300 | 3 | tout évènement : tracé |
| 100301 / 100302 | 5 / **10** | connexion refusée ; 5 refus en 5 minutes pour un même compte (force brute, T1110) |
| 100303 | **12** | jeton d'API SSWS créé : il agit avec tous les droits de son créateur (T1098.001) |
| 100304 | **12** | rôle d'administration accordé, à une personne ou à une application (T1098.003) |
| 100305 | **10** | politique d'authentification modifiée, désactivée ou supprimée (T1556) |
| 100306 | **12** | facteur MFA retiré ou réinitialisé (T1556.006) |
| 100307 | **12** | menace détectée par Okta, activité suspecte signalée (T1078.004) |
| 100308 | 8 | autorisation d'API accordée à une application (T1098) |
| 100309 | 8 | clé ou secret d'application créé, activé, supprimé (T1098.001) |
| 100310 | **10** | secret client affiché dans la console : il a pu être copié (T1552) |
| 100312 | **12** | jeton de rafraîchissement réutilisé après rotation : jeton possiblement volé (T1550.001) |
| 100313 | **10** | utilisateur supprimé : irréversible, un départ doit seulement désactiver (T1531) |
| 100311 | **10** | collecteur en échec : plus aucun évènement Okta n'arrive |

**Sur le journal réel du lab** (23 au 29/11/2026, 2 691 évènements), les règles font ressortir :

| Constat | Règle |
|---|---|
| **5 jetons d'API SSWS créés en deux jours** (`iam-lab-mfa` deux fois, `iam-lab-midpoint`, `iam-lab-bastion`, `iam-lab-nhi-inventaire`), tous révoqués depuis. C'est ce qui a conduit à les remplacer par des applications de service | 100303 |
| Rôle Read-only Admin accordé à `iam-lab-lecture` puis à `wazuh-okta-logs` | 100304 |
| Secret client de `wazuh-lab-oauth2-proxy` **affiché 8 fois** le 28/11, pendant la mise au point du SSO de Wazuh | 100310 |
| Chaque application de service reçoit d'abord un secret client, affiché puis supprimé au passage à la clé publique : la trace montre qu'aucun secret n'est resté actif | 100309, 100310 |
| **Jeton de rafraîchissement réutilisé** le 28/11 à 13 h 41 : Okta a révoqué la chaîne de jetons | 100312 |
| **Un utilisateur supprimé** le 30/11 par `iam-jml-provisioning`, pendant sa mise au point : le rôle personnalisé comprenait la suppression. Corrigé dans Okta ; la règle 100313 a été écrite à partir de cet évènement | 100313 |

**Retrouver ces alertes dans le dashboard :**

1. Ouvrir `https://wazuh.localhost` : oauth2-proxy redirige vers la connexion Okta (MFA), puis vers le dashboard.
2. **Threat Hunting > Events**, période « Last 7 days ».
3. Filtre DQL des alertes Okta de niveau 8 et plus (règles 100303 à 100313) :
   ```
   rule.id:(100303 or 100304 or 100308 or 100309 or 100310 or 100312 or 100313)
   ```
   Synchronisation JML vue par le SIEM : `data.okta.actor.displayName:"iam-jml-provisioning"`.
4. Colonnes à afficher (champ > **Add**) : `data.okta.published` (heure réelle chez Okta), `rule.id`,
   `rule.level`, `data.okta.eventType`, `data.okta_targets`. Sans colonne choisie, le document entier
   s'affiche, avec l'adresse, l'IP et la ville de la personne qui a agi : ne pas publier de capture dans cet état.
Dans le dashboard Wazuh (Threat Hunting), les alertes réelles de niveau 8 à 12 avec l'heure de l'évènement chez
Okta (`data.okta.published`). Les colonnes sont choisies : ni adresse, ni IP, ni lieu.

<p align="center">
  <img src="screenshots/wazuh-alertes-okta.png" width="90%" alt="Dashboard Wazuh : alertes Okta réelles, dont utilisateur supprimé (100313), rôle accordé (100304), autorisation d'API (100308), clés d'application (100309), secret client affiché (100310)" />
  <br/>
  <sub>Dashboard Wazuh : alertes Okta réelles, dont utilisateur supprimé (100313), rôle accordé (100304), autorisation d'API (100308), clés d'application (100309), secret client affiché (100310)</sub>
  <br/><br/>
</p>

La synchronisation JML vue par le SIEM : chaque action de l'application de service `iam-jml-provisioning`,
création, activation, groupes, désactivation, jusqu'à la suppression levée en alerte de niveau 10.

<p align="center">
  <img src="screenshots/wazuh-synchro-jml-okta.png" width="90%" alt="Dashboard Wazuh : actions de iam-jml-provisioning (création, groupes, désactivation) et suppression d'utilisateur en alerte 100313" />
  <br/>
  <sub>Dashboard Wazuh : actions de iam-jml-provisioning (création, groupes, désactivation) et suppression d'utilisateur en alerte 100313</sub>
  <br/><br/>
</p>

Les 4 règles 100308, 100309, 100310 et 100312 ont été écrites après ce premier relevé, à partir de
ce qu'il montrait. Leurs évènements réels ont été rejoués : 36 évènements, 36 alertes.

**Tests** (`scripts/test-wazuh-rules.sh`) :
- 34 cas d'injection, dont 20 Okta, et 13 tests du collecteur sans réseau : assertion signée et
  vérifiée, `jti` unique, en-têtes `Link` multiples, vérification TLS, une alerte par panne, types stables
  pour l'indexer ;
- chaque alerte est rattachée à son évènement par son identifiant, parce que le vrai journal Okta
  arrive en même temps sur le manager.

### 🔹 VM Kali_PURPLE (attaquant du lab purple team, section 15)

La VM `Kali_PURPLE` sert de poste attaquant pour le lab purple team (section 15 : WAF, Zero Trust,
segmentation/détection). Deux interfaces réseau :

| Interface | IP | Méthode | Usage |
|---|---|---|---|
| `eth0` | `192.168.10.9/24` | DHCP (bail ~20 min, **change**) | réseau `192.168.10.0/24` (celui de DC1) |
| `eth1` | `192.168.182.50/24` | **statique** (NetworkManager, `ipv4.method: manual`) | adresse stable à utiliser pour SSH et les futures intégrations (ex. agent Wazuh) |

⚠️ Toujours viser `192.168.182.50` (utilisateur `daily_kmen`, clé SSH dédiée) pour joindre cette VM —
`192.168.10.9` est dynamique et peut changer au renouvellement du bail DHCP.

---

# ⏸️ 13. Mettre le labo en pause / le reprendre

Le cluster (control-plane + 2 workers + registry mirror) consomme plusieurs Go de RAM en continu.
S'il n'est pas utilisé, on peut le stopper sans rien perdre (config, dashboards, données) — les
conteneurs Docker sont juste arrêtés, pas supprimés :

```bash
# Mettre en pause (libère la RAM)
docker stop kind-worker kind-worker2 kind-control-plane kind-cloud-provider kind-registry-mirror

# Reprendre plus tard, état identique
docker start kind-worker kind-worker2 kind-control-plane kind-cloud-provider kind-registry-mirror
```

⚠️ Si le réseau Docker `kind` a été supprimé entre-temps (ex: `docker network prune`), ce redémarrage
échoue avec `network ... not found` — irrécupérable. Dans ce cas, repartir de la section 5
(`kind delete cluster` puis `kind create cluster`).

---

# 🧹 14. Nettoyage du cluster et des images Docker inutiles

Contrairement à la pause ci-dessus, ceci **supprime définitivement** le cluster et son état :

```bash
kind delete cluster --name kind
docker system prune -af
```

---

# 🟣 15. Lab Purple Team : WAF + Zero Trust + Segmentation/Détection

> ✅ **Validé de bout en bout.** La chaîne réseau complète (pfSense, Squid, Suricata, Okta, WAF, Juice
> Shop) est montée sur VMware et opérationnelle sur la VM cible. Les attaques de vérification depuis
> Kali_PURPLE (SQLi, XSS) sont bloquées par le WAF, et l'agent Wazuh de la VM cible remonte ces
> alertes (`1004xx`) au dashboard. Les alertes réseau Suricata (`1005xx`), y compris les règles
> personnalisées de détection JA3 (client scripté) et JA4 (accès direct par IP sans SNI), remontent
> elles aussi au dashboard depuis pfSense (voir « Transport des alertes Suricata » et « Règles
> Suricata personnalisées » ci-dessous).

Ce lab combine quatre axes de sécurité réseau autour d'une boucle complète
*attaque → détection → correction* :

1. **WAF** (reverse-proxy + ModSecurity/OWASP CRS) devant [OWASP Juice Shop](https://owasp.org/www-project-juice-shop/).
2. **Proxy sortant filtré** (Squid sur pfSense) : la VM cible n'a qu'un accès Internet restreint
   (Docker Hub, Okta), pas un accès libre.
3. **Zero Trust Okta** (`oauth2-proxy`) devant l'application, même tenant Okta que pour Wazuh
   (section 10), nouvelle Application Integration dédiée.
4. **Segmentation + détection** : pfSense en coupure (DMZ), Suricata en IDS, alertes remontées au
   SIEM Wazuh du lab (section 12).

### 🔹 Prérequis VMware : réseaux et VM

Avant toute configuration pfSense/Squid/Suricata, trois VM doivent exister sur deux réseaux VMware
distincts. C'est l'étape qui manque le plus si on part de zéro — à faire dans cet ordre.

**1. Les deux réseaux**, dans VMware Workstation : menu *Edit → Virtual Network Editor* (bouton
*Change Settings*, droits administrateur Windows requis) :

| VMnet | Rôle | Type | Sous-réseau | DHCP |
|---|---|---|---|---|
| `vmnet1` | Réseau "attaquant" : Kali_PURPLE + WAN de pfSense | Host-only (celui que VMware crée par défaut) | `192.168.182.0/24` | **Activé** côté VMware (`vmnetdhcp.conf`) : c'est lui qui donne son IP au WAN de pfSense |
| `vmnet2` | DMZ : LAN de pfSense + VM cible | Host-only, **Custom** (à créer, n'existe pas par défaut) | `192.168.50.0/24` | **Désactivé** côté VMware — c'est pfSense qui sert le DHCP sur son interface LAN, pas Windows |

Le sous-réseau par défaut de `vmnet1` dépend de l'installation VMware et n'est pas forcément
`192.168.182.0/24`. Dans l'éditeur, sélectionner `VMnet1` dans la liste, puis dans le champ
**Subnet IP** taper `192.168.182.0` (masque `255.255.255.0` reste `/24`), et cliquer **Apply**. Si
le champ est grisé, cocher d'abord *"Use local DHCP service..."* n'est pas nécessaire pour éditer le
sous-réseau, mais le bouton *Change Settings* en haut de la fenêtre (droits admin) doit avoir été
cliqué une fois pour débloquer l'édition de ce VMnet.

⚠️ Sur `vmnet2`, ne pas cocher "Use local DHCP service" dans l'éditeur : avec deux serveurs DHCP sur
le même segment (Windows et pfSense), la VM cible peut recevoir une IP du mauvais, et le NAT de
pfSense vers `192.168.50.101` (plus bas) ne correspond plus à rien.

**2. VM pfSense** (ISO officielle, [pfsense.org](https://www.pfsense.org/download/)) : 2 cartes
réseau virtuelles — la première sur `vmnet1` (WAN), la seconde sur `vmnet2` (LAN). Après
l'installation, dans la console pfSense (option **1**, *Assign Interfaces*) : confirmer `em0` = WAN,
`em1` = LAN. Puis option **2** pour fixer l'IP du LAN à `192.168.50.1/24` avec serveur DHCP activé
sur cette interface (c'est ce DHCP, pas celui de Windows, que la VM cible utilisera). Le WAN récupère
son IP par DHCP depuis `vmnet1` (ici `192.168.182.130`, peut varier).

**3. VM Kali_PURPLE** : voir section 12 ("VM Kali_PURPLE") pour le détail des deux interfaces —
`eth1` doit être sur `vmnet1` (IP statique `192.168.182.50/24`, calée dans le même sous-réseau que
le WAN de pfSense ci-dessus).

**4. VM cible** (Debian/Ubuntu minimal, Docker) : une seule carte réseau, sur `vmnet2`. Voir
"Réseau de la VM cible" ci-dessous pour son adressage.

### 🔹 Architecture cible

```mermaid
%%{init: {"flowchart":{"wrappingWidth":120}, "themeVariables":{"fontSize":"12px"}}}%%
flowchart TB
  K["🐉 Kali_PURPLE<br/>192.168.182.50"]:::risk
  P["🧱 pfSense<br/>Suricata + Squid"]:::pam
  O["🔑 oauth2-proxy<br/>Okta OIDC"]:::okta
  W["🛡️ nginx + ModSecurity<br/>OWASP CRS"]:::k8s
  J["🎯 Juice Shop"]:::k8s
  SIEM["☸️ Wazuh<br/>1004xx WAF<br/>1005xx Suricata"]:::k8s
  K --> P --> O --> W --> J
  P -.-> SIEM
  W -.-> SIEM
  classDef risk fill:#fee2e2,stroke:#dc2626,stroke-width:2px,color:#7f1d1d
  classDef pam fill:#ffedd5,stroke:#ea580c,stroke-width:2px,color:#1f2328
  classDef okta fill:#dbeafe,stroke:#2563eb,stroke-width:2px,color:#1f2328
  classDef k8s fill:#ede9fe,stroke:#7c3aed,stroke-width:2px,color:#1f2328
```

Ordre de la chaîne : `pfSense → oauth2-proxy → nginx+ModSecurity → Juice Shop`. L'authentification
Okta protège l'accès légitime ; le WAF inspecte/bloque tout le trafic, y compris les tentatives
d'authentification elles-mêmes.

**Réseau de la VM cible** : sa carte réseau unique doit être sur le même VMnet custom que
l'interface LAN de pfSense (ici `vmnet2`, le réseau `192.168.50.0/24`), en VMware *Settings →
Network Adapter → Custom*. Elle obtient son IP (`192.168.50.101`) par DHCP — servi par pfSense
lui-même sur son interface LAN, aucune configuration DHCP côté hôte Windows n'est nécessaire ou
attendue sur ce VMnet. Sa sortie Internet passe uniquement par pfSense → Squid (voir plus bas),
jamais directement.

**Port forward WAN → DMZ** (pfSense, *Firewall → NAT → Port Forward*) pour que Kali_PURPLE atteigne
la cible :

- Interface : WAN, protocole : TCP
- Destination port range : `HTTPS (443)` à `HTTPS (443)` (un port unique, pas une plage)
- Redirect target IP : `192.168.50.101`, Redirect target port : `HTTPS (443)` (un port unique)
- "Add associated filter rule" coché (crée la règle de pare-feu WAN correspondante)
- Pour rediriger aussi le port 80, créer une seconde règle séparée (`80 → 80`) plutôt que d'étendre
  celle-ci en plage `80-443` : pfSense traduirait alors chaque port de la plage un par un à partir du
  premier port de redirection (`443` deviendrait `806`, pas `443`).

**Sortie Internet réelle pour pfSense (Squid, résolution DNS, Okta)** : le VMnet du WAN côté
Kali_PURPLE est volontairement en mode "Hôte uniquement" dans VMware (il ne simule qu'un attaquant,
pas une vraie connexion Internet), donc il ne peut pas servir de sortie pour Squid. pfSense reçoit
une interface réseau supplémentaire dédiée à cette sortie, sur un VMnet déjà en mode NAT (aucune IP
existante à changer) :

- VMware, VM pfSense-DMZ → Settings → **Add** → Network Adapter → Custom → le VMnet déjà en NAT
- pfSense, console → **1) Assign Interfaces** → assigner la nouvelle carte (ex. `em2`)
- Interfaces → **OPT1** : Enable, IPv4 Configuration Type **DHCP**, Save, Apply Changes
- System → Routing → Gateways : un gateway dynamique pour OPT1 est créé automatiquement et devient la
  gateway par défaut (repérable par l'icône de globe à côté de son nom dans la liste)

<p align="center">
  <img src="screenshots/pfsense-gateway-opt1.png" width="80%" alt="pfSense System > Routing > Gateways : OPT1_DHCP marqué comme gateway par défaut (icône de globe)" />
  <br/>
  <sub>pfSense System > Routing > Gateways : OPT1_DHCP marqué comme gateway par défaut (icône de globe)</sub>
  <br/><br/>
</p>

### 🔹 Fichiers du lab

```
purple-lab/
├── docker-compose.yml       (juice-shop, waf, oauth2-proxy, modsec-forwarder)
├── .env.example             (variables Okta — copier en .env, jamais commité)
├── deploy-purple-lab.sh     (certificat TLS auto-signé + docker compose up)
├── deploy-wazuh-agent.sh    (installe et enregistre l'agent Wazuh sur cette VM)
├── modsec-forwarder.py      (réduit le journal d'audit ModSecurity avant lecture par l'agent Wazuh)
├── Dockerfile.forwarder
└── wazuh-syslog-relay/
    ├── tcp_udp_relay.py     (relais TCP->UDP interne au pod wazuh-manager-master-0)
    └── udp-relay-syslog.ps1 (relais UDP->TCP côté Windows, voir « Transport des alertes Suricata »)
```

Côté Wazuh (`wazuh/wazuh_managers/wazuh_conf/`) :

- `master.conf` : nouveau bloc `<remote>` (syslog/UDP, port 514) pour les alertes Suricata de pfSense.
- `local_decoder.xml` *(nouveau)* : décodeurs `suricata` et `suricata-alert`, format réel validé sur
  un déploiement (voir « Transport des alertes Suricata »).
- `local_rules.xml` : deux nouveaux groupes, `modsecurity,waf,` (règles `1004xx`) et
  `suricata,network_ids,` (règles `1005xx`).
- `wazuh-master-svc.yaml` : port `syslog` (514/UDP) ajouté au Service `wazuh`, déclaré mais plus
  utilisé par le chemin actif (voir « Transport des alertes Suricata »).

| Règle | Niveau | Évènement |
|---|---|---|
| 100400 | 3 | requête évaluée par le WAF : tracée |
| 100401 | 8 | requête bloquée par ModSecurity (CRS) |
| 100402 | **12** | sévérité CRITICAL (ex. injection SQL) bloquée (T1190) |
| 100403 | **10** | 8 requêtes bloquées en 2 min depuis la même IP : scan automatisé (T1595) |
| 100500 | 3 | alerte Suricata : tracée |
| 100501 | 8 | alerte Suricata priorité moyenne |
| 100502 | **12** | alerte Suricata priorité haute (T1190) |

Chaîne WAF validée de bout en bout sur un déploiement réel : les requêtes malveillantes envoyées
depuis Kali_PURPLE sont bloquées par ModSecurity, réduites par `modsec-forwarder.py`
(`forwarder-output/modsec-events.json`), lues par l'agent Wazuh de la VM cible et déclenchent bien
la règle `100401` dans le dashboard (Threat Hunting, `rule.id:100401`).

<p align="center">
  <img src="screenshots/purple-lab-waf-alert-100401.png" width="90%" alt="Dashboard Wazuh, Threat Hunting, filtre rule.id:100401 : 2780 alertes WAF pour l'agent purple-lab-ubunt-yuh" />
  <br/>
  <sub>Dashboard Wazuh, Threat Hunting, filtre rule.id:100401 : 2780 alertes WAF pour l'agent purple-lab-ubunt-yuh</sub>
  <br/><br/>
</p>

Chaîne Suricata validée de bout en bout sur un déploiement réel elle aussi : une requête envoyée
depuis Kali_PURPLE déclenche une alerte sur les deux instances Suricata (WAN et LAN) de pfSense,
relayée en syslog jusqu'au manager Wazuh (voir « Transport des alertes Suricata » ci-dessous), et
remonte bien comme attendu en règle `100500` dans le dashboard. Comme pour le collecteur Okta (414
alertes rejetées au premier essai, section 12), le format réel du syslog pfSense a nécessité
d'ajuster le décodeur une fois les premières alertes réelles observées (voir le format documenté
dans `local_decoder.xml`).

### 🔹 Agent Wazuh sur la VM cible

[`deploy-wazuh-agent.sh`](purple-lab/deploy-wazuh-agent.sh) installe le paquet, configure
`ossec.conf` (manager, `localfile` sur `forwarder-output/modsec-events.json`) et enregistre
l'agent — idempotent, à relancer sans risque après un premier succès.

**Prérequis :**

- `packages.wazuh.com` autorisé dans la whitelist Squid de pfSense (dépôt apt de l'agent) — sans ça
  `apt-get update` échoue en `403` sur ce domaine.
- Port-forwards Windows vers l'IP de la VM cible, et règle de pare-feu scopée à cette IP (PowerShell
  administrateur) :
  ```powershell
  kubectl -n wazuh port-forward --address <IP-DMZ-hôte-Windows> svc/wazuh 1515:1515
  kubectl -n wazuh port-forward --address <IP-DMZ-hôte-Windows> svc/wazuh-workers 1514:1514

  New-NetFirewallRule -DisplayName 'Wazuh - agent purple-lab' -Direction Inbound -Protocol TCP `
    -LocalAddress <IP-DMZ-hôte-Windows> -LocalPort 1514,1515 -RemoteAddress <IP-VM-cible> -Action Allow -Profile Any
  ```

**Sur la VM cible**, mot de passe d'enregistrement depuis
`wazuh/secrets/wazuh-authd-pass-secret.yaml` :

```bash
cd purple-lab
sudo WAZUH_MANAGER_IP=<IP-DMZ-hôte-Windows> WAZUH_REGISTRATION_PASSWORD=<mot-de-passe> ./deploy-wazuh-agent.sh
```

Vérifier depuis le cluster :

```bash
kubectl -n wazuh exec wazuh-manager-master-0 -- /var/ossec/bin/agent_control -l
```

### 🔹 Transport des alertes Suricata (syslog/UDP)

**Suricata sur deux interfaces.** pfSense ne voit, sur son interface WAN, que le trafic *avant*
traduction par la règle NAT (Firewall → NAT → Port Forward, voir ci-dessus) : une règle Suricata
écrite sur l'IP interne réelle de la cible ne peut donc jamais matcher sur la capture WAN. Suricata
est donc actif sur **les deux interfaces** (`Services → Suricata → Interfaces`), WAN et LAN, avec
les mêmes règles personnalisées sur chacune : seule l'instance LAN voit l'IP interne réelle après
NAT.

**Route statique sur Kali_PURPLE.** Sans route explicite, le trafic de Kali_PURPLE vers le réseau
de la DMZ (`192.168.50.0/24`) repart par la route par défaut de `eth0` (un VMnet sans rapport),
sans jamais passer par pfSense (`Diagnostics → States` reste alors vide côté pfSense). Route à
ajouter sur Kali_PURPLE (non persistante, à refaire après un redémarrage de la VM) :

```bash
sudo ip route add 192.168.50.0/24 via 192.168.182.130 dev eth1   # 192.168.182.130 = IP WAN de pfSense
```

**`kubectl port-forward` ne gère pas l'UDP.** Une première approche (`extraPortMappings` statique
dans `kind-config.yaml`, port hôte `514` vers le `nodePort` `30514` du Service `wazuh`) s'est
révélée peu fiable : le mapping se rompt silencieusement après un simple redémarrage interne du pod
`wazuh-manager-master-0`, sans que la cause ait pu être identifiée (règles `iptables` et IP du pod
pourtant correctes). Le chemin retenu remplace ce flux UDP bout en bout par un relais TCP, que
`kubectl port-forward` sait gérer de façon fiable :

```
pfSense (syslog UDP, Remote Logging "Everything")
  → relais UDP->TCP Windows (purple-lab/wazuh-syslog-relay/udp-relay-syslog.ps1)
  → kubectl port-forward --address <IP-DMZ-hôte-Windows> pod/wazuh-manager-master-0 6514:6514 (TCP)
  → relais TCP->UDP interne au pod (purple-lab/wazuh-syslog-relay/tcp_udp_relay.py)
  → 127.0.0.1:514 (wazuh-remoted, d'où allowed-ips=127.0.0.1/32 dans master.conf)
```

Sur pfSense : `Status → System Logs → Settings` → **Remote Logging Options**, cocher Everything,
destination `<IP-DMZ-hôte-Windows>:514` (UDP). Sur Windows, deux fenêtres PowerShell **séparées**
doivent tourner en continu (lancer les deux dans la même fenêtre tue le port-forward) :

```powershell
# Fenêtre 1 (admin, contexte kubectl kind-kind)
kubectl -n wazuh port-forward --address <IP-DMZ-hôte-Windows> pod/wazuh-manager-master-0 6514:6514

# Fenêtre 2
powershell.exe -ExecutionPolicy Bypass -File .\udp-relay-syslog.ps1
```

Le relais interne au pod (`tcp_udp_relay.py`) vit dans `/tmp`, donc non persistant : à redéployer
après chaque redémarrage du pod (`kubectl apply -k`, ou tout évènement qui recrée le pod) :

```bash
kubectl -n wazuh cp purple-lab/wazuh-syslog-relay/tcp_udp_relay.py \
  wazuh-manager-master-0:/tmp/tcp_udp_relay.py
kubectl -n wazuh exec wazuh-manager-master-0 -- \
  sh -c 'nohup python3 /tmp/tcp_udp_relay.py > /tmp/relay.log 2>&1 &'
```

Restreindre l'exposition via une règle de pare-feu Windows scopée à l'IP WAN de pfSense (PowerShell
administrateur) :

```powershell
New-NetFirewallRule -DisplayName 'Wazuh - syslog pfSense (lab purple team)' -Direction Inbound `
  -Protocol UDP -LocalPort 514 -RemoteAddress <IP-WAN-pfSense> -Action Allow -Profile Any
```

<p align="center">
  <img src="screenshots/pfsense-suricata-remote-syslog.png" width="80%" alt="pfSense Status > System Logs > Settings : Remote Logging vers l'hôte Windows, port 514/UDP" />
  <br/>
  <sub>pfSense Status > System Logs > Settings : Remote Logging vers l'hôte Windows, port 514/UDP</sub>
  <br/><br/>
  <img src="screenshots/pfsense-suricata-firewall-rule.png" width="80%" alt="Règle de pare-feu Windows (New-NetFirewallRule) scopée à l'IP WAN de pfSense pour le syslog" />
  <br/>
  <sub>Règle de pare-feu Windows (New-NetFirewallRule) scopée à l'IP WAN de pfSense pour le syslog</sub>
  <br/><br/>
</p>

**Format réel du syslog pfSense.** L'option « Send Alerts to System Log » de Suricata n'émet
**aucun** token de hostname avant `suricata[pid]:` ; le pré-décodeur syslog générique de Wazuh
interprète alors ce `suricata[pid]:` lui-même comme le hostname, laissant `program_name` vide. Un
décodeur basé sur `<program_name>` ne peut donc jamais matcher ce format réel : `local_decoder.xml`
utilise à la place un `<prematch>` sur `^suricata\[\d+\]:`. Ce point explique, comme pour le
collecteur Okta (section 12), pourquoi le format n'a pu être figé qu'après observation d'une
alerte réelle plutôt que deviné à l'avance.

### 🔹 Règles Suricata personnalisées (détection JA3/JA4)

Les règles custom vivent uniquement dans la configuration pfSense (`Services → Suricata → instance
→ Rules → Custom`), pas dans ce repo. À appliquer **à l'identique sur les deux instances** (WAN et
LAN, voir « Suricata sur deux interfaces » ci-dessus) :

```
alert tcp $EXTERNAL_NET any -> $HOME_NET any (msg:"CUSTOM SCAN Many SYN to closed ports (possible port scan)"; flags:S; threshold:type both, track by_src, count 20, seconds 10; classtype:attempted-recon; sid:9000001; rev:1;)
alert tls any any -> any any (msg:"PURPLE-LAB JA3 scripted client detected (curl)"; flow:to_server; ja3.hash; content:"adc2bd4bb269872516eeaa7ade78fe75"; classtype:policy-violation; sid:9000010; rev:1;)
alert tls any any -> any any (msg:"PURPLE-LAB JA4 direct IP access without SNI"; flow:to_server; ja4.hash; content:"i"; offset:3; depth:1; classtype:policy-violation; sid:9000011; rev:1;)
```

- `sid:9000001` : scan de ports (diagnostic initial, conservé).
- `sid:9000010` : empreinte JA3 de `curl` capturée depuis Kali_PURPLE (`tshark -r <capture>.pcap -Y
  "tls.handshake.type==1" -T fields -e tls.handshake.ja3`) — détecte un client scripté
  (curl/python-requests/sqlmap ont chacun un JA3 distinct des navigateurs réels).
- `sid:9000011` : le format JA4 encode la présence du SNI en 4ᵉ caractère du hash (`d` = SNI présent,
  `i` = absent, ex. `t13i9012h2_...`) — `content:"i"; offset:3; depth:1;` cible directement cette
  position sans `pcre`, sans dépendre d'une valeur de hash précise.

<p align="center">
  <img src="screenshots/pfsense-suricata-custom-rules.png" width="80%" alt="pfSense Services > Suricata > Rules > Custom : les trois règles personnalisées (9000001, 9000010, 9000011)" />
  <br/>
  <sub>pfSense Services > Suricata > Rules > Custom : les trois règles personnalisées (9000001, 9000010, 9000011)</sub>
  <br/><br/>
  <img src="screenshots/purple-lab-ja3-ja4-alerts.png" width="90%" alt="pfSense Services > Suricata > Alerts : alertes 9000010 (JA3) et 9000011 (JA4) déclenchées par un même curl depuis Kali_PURPLE" />
  <br/>
  <sub>pfSense Services > Suricata > Alerts : alertes 9000010 (JA3) et 9000011 (JA4) déclenchées par un même curl depuis Kali_PURPLE</sub>
  <br/><br/>
  <img src="screenshots/purple-lab-suricata-alert-100502.png" width="90%" alt="Dashboard Wazuh, Threat Hunting, filtre rule.id:100502 : les alertes JA3/JA4 remontées jusqu'au manager Wazuh" />
  <br/>
  <sub>Dashboard Wazuh, Threat Hunting, filtre rule.id:100502 : les alertes JA3/JA4 remontées jusqu'au manager Wazuh</sub>
  <br/><br/>
</p>

**Prérequis JA3 : l'empreinte doit être activée explicitement.** Le réglage `ja3-fingerprints` n'a
**aucune case dans la GUI pfSense** (ni par instance dans *Interface Settings*, ni dans *Global
Settings*) ; laissé à `off`, la règle `sid:9000010` ne déclenche jamais, sans erreur ni log. À
vérifier et corriger par fichier, un par instance (`/usr/local/etc/suricata/suricata_<id>_<iface>/suricata.yaml`,
section `app-layer → protocols → tls`). Il n'existe **aucun chemin GUI** pour ce réglage : il faut
un accès shell sur pfSense — console VMware, option **8) Shell**, ou en SSH une fois activé (console,
option **14) Enable Secure Shell (sshd)**, puis `ssh admin@<IP-pfSense>`) :

```
ls /usr/local/etc/suricata/                              # repère les dossiers suricata_<id>_<iface> (un par instance)
grep -n ja3-fingerprints /usr/local/etc/suricata/suricata_<id>_<iface>/suricata.yaml
sed -i '' 's/ja3-fingerprints: off/ja3-fingerprints: yes/' /usr/local/etc/suricata/suricata_<id>_<iface>/suricata.yaml
```

(`sed -i ''` avec l'argument vide : c'est le `sed` BSD de pfSense, pas GNU — sans cet argument la
commande échoue.)

Puis redémarrer le process Suricata de cette instance — soit depuis la GUI (`Services → Suricata →
Interfaces`, icône redémarrer), soit directement en shell :

```
ps auxww | grep suricata                                 # relever le PID et la ligne de commande exacte de l'instance
kill <PID>
/usr/local/bin/suricata -i <iface> -D -c /usr/local/etc/suricata/suricata_<id>_<iface>/suricata.yaml --pidfile /var/run/suricata_<iface><id>.pid
```

**Ne pas resauvegarder l'onglet *Interface Settings* de cette instance après l'édition manuelle** :
cela régénère `suricata.yaml` depuis la config stockée par la GUI et écrase le changement. JA4 ne
nécessite aucun réglage équivalent (calculé par défaut sur cette version de Suricata).

### 🔹 Vérification de la chaîne complète

**Résultat attendu**, une fois les quatre axes en place :

- <img src="screenshots/pfsense-logo.png" height="16" alt="" /> **Proxy sortant filtré (Squid sur
  pfSense)** : la VM cible ne sort que vers Docker Hub, Quay et Okta ; tout le reste est bloqué
  (`403 ERR_ACCESS_DENIED`).
- <img src="screenshots/waf-icon.png" width="16" alt="" /> **WAF (ModSecurity/OWASP CRS)** : une
  tentative d'injection SQL est bloquée (`403`, règle `949110`, score d'anomalie dépassé) et
  journalisée dans l'audit log.
- **Zero Trust Okta** : accès à Juice Shop refusé sans authentification, redirection `302` vers
  Okta, session valide après connexion.
  <p align="center">
    <img src="screenshots/purple-lab-waf-okta-app.png" width="40%" alt="Application Okta purple-lab-waf, active" />
    <br/>
    <sub>Application Okta purple-lab-waf, active</sub>
    <br/><br/>
  </p>
- **Segmentation + détection (Suricata sur pfSense)** : une requête envoyée depuis Kali_PURPLE
  déclenche une alerte sur les instances WAN et LAN de Suricata, relayée en syslog jusqu'au
  dashboard Wazuh (règle `100500`, voir « Transport des alertes Suricata » ci-dessus).
- **Détection JA3/JA4 (Suricata)** : un `curl` depuis Kali_PURPLE déclenche à la fois l'alerte JA3
  (client scripté, `sid:9000010`) et l'alerte JA4 (accès direct par IP sans SNI, `sid:9000011`), voir
  « Règles Suricata personnalisées » ci-dessus.

<p align="center">
  <img src="screenshots/purple-lab-juice-shop.png" width="90%" alt="Juice Shop accessible après authentification Okta, derrière oauth2-proxy et le WAF" />
  <br/>
  <sub>Juice Shop accessible après authentification Okta, derrière oauth2-proxy et le WAF</sub>
  <br/><br/>
</p>

---

## 📜 Licence

Publié sous licence [MIT](LICENSE) © 2026 Anne-LaureS : réutilisation libre, à condition de conserver la
mention de copyright. Fourni « tel quel », sans garantie.
