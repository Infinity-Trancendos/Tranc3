# Fleet status

Measured 2026-12-31 22:12 UTC by `scripts/fleet_check.py`. Regenerate with `make fleet-check`.

**Healthy** means the service starts on its own, from what its Dockerfile copies and
installs, and answers `/health`. It does not show that it can reach its dependencies,
that its features work, or that it is deployed anywhere.

| Result | Services |
|---|---:|
| healthy | 83 |
| not checked | 92 |
| **total** | **175** |

## Not checked

| Service | Port | Detail |
|---|---:|---|
| `airflow` |  | ready-made image apache/airflow:3.3.2@sha256:e9982ad3f49a60418622e1baf80c34b0daf3fa5091a336cb5ee61f0cdd189371 |
| `alertmanager` |  | ready-made image prom/alertmanager:v0.27.0@sha256:e13b6ed5cb929eeaee733479dce55e10eb3bc2e9c4586c705a4e8da41e5eacf5 |
| `authentik-db` |  | ready-made image postgres:15-alpine@sha256:f7d23353e1b15400d22ebe31189f4d314b87a4c129cc400c8c2d8d4ca127bf81 |
| `authentik-redis` |  | ready-made image redis:8-alpine@sha256:3811787313eba226a2ef38658c6ccb91cd5e110edc89c37767de373120a0e5a0 |
| `authentik-server` |  | ready-made image ghcr.io/goauthentik/server:latest@sha256:36233579415aa2e2e52a6b0c45736cb871fe71460bfe0cf95d83f67528fb1182 |
| `authentik-worker` |  | ready-made image ghcr.io/goauthentik/server:latest@sha256:36233579415aa2e2e52a6b0c45736cb871fe71460bfe0cf95d83f67528fb1182 |
| `blackbox-exporter` |  | ready-made image prom/blackbox-exporter:v0.25.0@sha256:b04a9fef4fa086a02fc7fcd8dcdbc4b7b35cc30cdee860fdc6a19dd8b208d63e |
| `bookstack` |  | ready-made image lscr.io/linuxserver/bookstack:latest@sha256:99cd1f5707c1911afad213adec5c9739763b76f843d1477142231834ecdcb6f7 |
| `bookstack-db` |  | ready-made image mariadb:12@sha256:2bdff1534a7e569fecaf4b10b66ad0d410806e382d9db29ba305448addda97c4 |
| `bullmq-queue-service` |  | not a Python image (node:24-slim) |
| `cadvisor` |  | ready-made image gcr.io/cadvisor/cadvisor:v0.49.2@sha256:aea169b3b211216d9d61c33455ec3a85d2b6f63d8889b1ebf41b97163cffbbc5 |
| `calcom` |  | ready-made image calcom/cal.com:latest@sha256:ace3bb1219fb7306585ab9f4d94d41af7ee064c343db0498173436bbe857bd49 |
| `calcom-db` |  | ready-made image postgres:15-alpine@sha256:f7d23353e1b15400d22ebe31189f4d314b87a4c129cc400c8c2d8d4ca127bf81 |
| `cranbania` |  | git submodule is not checked out here |
| `cuckoo` |  | ready-made image cuckoosandbox/cuckoo:latest |
| `dagster-webserver` |  | ready-made image ghcr.io/dagster-io/dagster:latest |
| `dependency-track-apiserver` |  | ready-made image dependencytrack/apiserver:latest@sha256:f1da63ed610a076eebb3e324e6d4669be9e13302a887f4884b5f8b3c8767cf46 |
| `dependency-track-frontend` |  | ready-made image dependencytrack/frontend:latest@sha256:8854a8320475b9992cd5b30c42b937b48f19c9b914ec6b9a22ffd079c4247279 |
| `dozzle` |  | ready-made image amir20/dozzle:latest@sha256:db7e19fd36189823c66239894e821561cb201248af35362ec6d39a08e23ff88b |
| `excalidraw` |  | ready-made image excalidraw/excalidraw:latest@sha256:f7ee194addd607bf831d2af0f0a34463dd4225e426cf35199ef0b12a803398e9 |
| `falco` |  | ready-made image falcosecurity/falco-no-driver:latest@sha256:ba05dfb209cc1c2e912ce116d230b5f59c4542e7286f05b663c499066d5d6a42 |
| `forgejo` |  | ready-made image codeberg.org/forgejo/forgejo:7@sha256:d1044fe10757f7cd7725fa470d9e27814d2c5426a114098c24da425d3f25eb49 |
| `forgejo-runner` |  | ready-made image ${RUNNER_IMAGE:-code.forgejo.org/forgejo/runner:3} |
| `gotenberg` |  | ready-made image gotenberg/gotenberg:8@sha256:87c16b9f364279d321bc9772d31fa58aa6abe036423c270698bd636c3a8e9466 |
| `grafana` |  | ready-made image grafana/grafana:13.1.6@sha256:d8276d620291d3aaae3e31dde6d63e6807afee49825f04e8aa7392bbe024216f |
| `ipfs` |  | ready-made image ipfs/kubo:v0.28.0@sha256:1f6e4f870bc3d5b90563a9d29fc399c53a16ef9cf6580e1491b7914a6c8e510e |
| `ipmi-exporter` |  | ready-made image prometheuscommunity/ipmi-exporter:v1.9.0@sha256:3e9f80832dee163d77e872934915ddb58b81bbafb4875c25663cfdf8a846e737 |
| `jaeger` |  | ready-made image jaegertracing/all-in-one:1.55@sha256:f6b5d09073f14f76873d300f565a6691d815e81bea8e07e1dc3ff67e0596dd4e |
| `kestra` |  | ready-made image kestra/kestra:latest-full@sha256:a105633a94ea55c068476d96223adf1fac17a8116179fd3b7c498253cd399eee |
| `krakend` |  | ready-made image devopsfaith/krakend:latest@sha256:f8bdaa8a1a43e157cdebadc8050f4bc8bf1432c29572968e0421c800ba590116 |
| `langfuse` |  | ready-made image langfuse/langfuse:latest@sha256:3d2ae888a0e6edb41fdba6e7d5baca5e4baede3a870dac7970dadd9d925b018e |
| `langfuse-db` |  | ready-made image postgres:16-alpine@sha256:721873c34ceb9f8d8fc265984940dc982404c105f19ad51be9fdc5970a6080ea |
| `litellm` |  | ready-made image ghcr.io/berriai/litellm:main-latest@sha256:846795f2a2b5787ce2155170fd33b9ae886fd925f26635424ee613d53ece2fa4 |
| `llama-cpp-server` |  | ready-made image ghcr.io/ggerganov/llama.cpp:server |
| `loki` |  | ready-made image grafana/loki:3.7.8@sha256:1107dd5274e0ada47e42472b7a7e71f3b2a2fe878878108f3e2f9e51528f0193 |
| `mattermost` |  | ready-made image mattermost/mattermost-team-edition:9 |
| `mattermost-db` |  | ready-made image postgres:16-alpine@sha256:721873c34ceb9f8d8fc265984940dc982404c105f19ad51be9fdc5970a6080ea |
| `meilisearch` |  | ready-made image getmeili/meilisearch:latest@sha256:8d6643d86d71fad6ad3cba92cde7ccfce9e4d6c384bda67598eb553571c32431 |
| `minio` |  | ready-made image minio/minio:latest@sha256:14cea493d9a34af32f524e538b8346cf79f3321eff8e708c1e2960462bd8936e |
| `misp` |  | ready-made image ghcr.io/misp/misp-docker/misp-core:latest@sha256:0eaa4e423d5cd965b7b76aa5665e81d5c05a35bc46a4ffec2ca52e0cfe627e86 |
| `misp-db` |  | ready-made image mysql:26.7@sha256:66aec17cd21a956029b83f083b813073859e8355dc1a00e55df6ba02f0e32345 |
| `misp-redis` |  | ready-made image redis:8-alpine@sha256:3811787313eba226a2ef38658c6ccb91cd5e110edc89c37767de373120a0e5a0 |
| `n8n` |  | ready-made image n8nio/n8n:latest@sha256:87e0bab2c93192e8dd885ff7b0697c22a1bd97489568a8c67cc140fd7dbb342d |
| `nats` |  | ready-made image nats:2.10-alpine@sha256:b83efabe3e7def1e0a4a31ec6e078999bb17c80363f881df35edc70fcb6bb927 |
| `netdata` |  | ready-made image netdata/netdata:latest@sha256:69f2e706d9b8e2c4f72e65b106cbcf60277ff070883e45149eebe8241d6f0196 |
| `nexus-ws-rs` |  | not a Python image (debian:bookworm-slim) |
| `node-exporter` |  | ready-made image prom/node-exporter:v1.7.0@sha256:4cb2b9019f1757be8482419002cb7afe028fdba35d47958829e4cfeaf6246d80 |
| `ollama` |  | ready-made image ollama/ollama:latest@sha256:292ee7945dfc3d5840a181f3ab86fedb1e66703e02c8af98b50f4da56b7e278c |
| `openbao` |  | ready-made image openbao/openbao:latest@sha256:6d2b93856e3fcf7b18ad855a0b51eaba474dc8b79cf554379ea32034797d2acf |
| `openbas` |  | ready-made image filigran/openbas-platform:latest |
| `openbas-db` |  | ready-made image postgres:15-alpine@sha256:f7d23353e1b15400d22ebe31189f4d314b87a4c129cc400c8c2d8d4ca127bf81 |
| `openvas` |  | ready-made image greenbone/community-edition:latest |
| `otel-collector` |  | ready-made image otel/opentelemetry-collector-contrib:0.96.0@sha256:7ef2a2ff46b9e432321fdd63df104bfeedaf7b4e276950f42c634d0f23521fc4 |
| `outline` |  | ready-made image outlinewiki/outline:latest@sha256:832051f039b446c87aa23929cf92c00980c66aaa2d744d118c48c016ec816ad8 |
| `outline-db` |  | ready-made image postgres:15-alpine@sha256:f7d23353e1b15400d22ebe31189f4d314b87a4c129cc400c8c2d8d4ca127bf81 |
| `outline-redis` |  | ready-made image valkey/valkey:9-alpine@sha256:48332870af354a799964c0012ae1194a0bf2bf894eb508f945810596dc2d8d11 |
| `paperless` |  | ready-made image ghcr.io/paperless-ngx/paperless-ngx:latest@sha256:73a1d0bcc5b50cb501f084da795722aa5e2988c6bc9b26ca1ae493a57a490c06 |
| `paperless-db` |  | ready-made image postgres:15-alpine@sha256:f7d23353e1b15400d22ebe31189f4d314b87a4c129cc400c8c2d8d4ca127bf81 |
| `paperless-redis` |  | ready-made image redis:8-alpine@sha256:3811787313eba226a2ef38658c6ccb91cd5e110edc89c37767de373120a0e5a0 |
| `penpot-backend` |  | ready-made image penpotapp/backend:latest@sha256:3b7df71db88d7c478b6a10103acb4108fa86a17a47277de81437de3899959e9e |
| `penpot-db` |  | ready-made image postgres:15-alpine@sha256:f7d23353e1b15400d22ebe31189f4d314b87a4c129cc400c8c2d8d4ca127bf81 |
| `penpot-exporter` |  | ready-made image penpotapp/exporter:latest@sha256:3b6f9d808c777908e4f4e290e91458ec747678a7994e39125e4f3af4ef70ba9f |
| `penpot-frontend` |  | ready-made image penpotapp/frontend:latest@sha256:e1eb4756ec175eb71390f9bf0ddee819468d72f67f12cf3b1532bee8d591217e |
| `prefect-server` |  | ready-made image prefecthq/prefect:3-python3.12@sha256:f15a7bda40608ee890ff97e963ec3403dc25d633810a4ef1fff93ff303f4ef5f |
| `prometheus` |  | ready-made image prom/prometheus:v3.13.3@sha256:6976aa8a60fec930796ce5772b8d12da7a318a5daa8d40d69c5c7819a05eeed7 |
| `promtail` |  | ready-made image grafana/promtail:3.6.11@sha256:a761cb834cfaeee29745440d4884d6748f0a08d8f68928db1d707018c1dcfbe9 |
| `qdrant` |  | ready-made image qdrant/qdrant:latest@sha256:12364fe851b9f17356fc88189fc06d1b521262e04659ec7345975b00c9246a10 |
| `rate-limit-service-rs` |  | not a Python image (debian:bookworm-slim) |
| `remotion-render-service` |  | not a Python image (node:24-bookworm-slim) |
| `renovate-bot` |  | ready-made image renovate/renovate:latest@sha256:2c801b47ce82c349453e554188abe4fa0b51bde333cfea54e67ad8a88d525087 |
| `signoz-clickhouse` |  | ready-made image clickhouse/clickhouse-server:26.5.7-alpine@sha256:35b419db86eed71ab1c41c03b4fd1f39be26f41eb38b0866268e2ca162445105 |
| `signoz-frontend` |  | ready-made image signoz/frontend:latest@sha256:1c1bbb669cec1db31398aafdb8263c848107f78ef838d09659f01aa815362279 |
| `signoz-otel-collector` |  | ready-made image signoz/signoz-otel-collector:latest@sha256:deb566a7a3c0ba544ee58ccc92ee1f0e6da827bc40383e52f3c824705e100a3d |
| `signoz-query-service` |  | ready-made image signoz/query-service:latest@sha256:f65e3eb821a5ce0f30d766de792e83d9ac90cfd953dd5c3742056d2acc444b5c |
| `stirling-pdf` |  | ready-made image stirlingtools/stirling-pdf:latest@sha256:c195925341aa35ee5932d9c225edef48a92e46a1280963180d79619cb5f29e6e |
| `tempo` |  | ready-made image grafana/tempo:3.0.3@sha256:0296560ac66f8a3600d7fb3014a52c189d4d9c3549ad6ff441bf2409855d68d5 |
| `temporalite` |  | ready-made image temporalio/temporalite:latest |
| `tika` |  | ready-made image apache/tika:latest-full@sha256:80072bb73dd320a9de9709beb0b16d14dd6d2680376f8d31e498f55b633ba593 |
| `traefik` |  | ready-made image traefik:v3.0@sha256:a208c74fd80a566d4ea376053bff73d31616d7af3f1465a7747b8b89ee34d97e |
| `valkey` |  | ready-made image valkey/valkey:9-alpine@sha256:48332870af354a799964c0012ae1194a0bf2bf894eb508f945810596dc2d8d11 |
| `vault` |  | ready-made image hashicorp/vault:2.0@sha256:5be49781ecf78bfe775c5309c6a4d9f4e9e040b6c885c99eb2b12fb69855e1a2 |
| `vault-service-rs` |  | not a Python image (debian:bookworm-slim) |
| `victoriametrics` |  | ready-made image victoriametrics/victoria-metrics:latest@sha256:5eff7af5341e401471002f58d106d399e614a62f3d240f2dbc21901e49eed5dd |
| `vllm` |  | ready-made image vllm/vllm-openai:latest@sha256:8a69ffad015f138d7170c4ddc429e230a3bc1c1719f67e14324749df200a4b90 |
| `watchtower` |  | ready-made image containrrr/watchtower:1.7.1@sha256:6dd50763bbd632a83cb154d5451700530d1e44200b268a4e9488fefdfcf2b038 |
| `wazuh-dashboard` |  | ready-made image wazuh/wazuh-dashboard:4.8.2@sha256:38891174e822a459e3b21c16ddd633dea68dedcd892241410b5f6bd7a9cecf8a |
| `wazuh-indexer` |  | ready-made image wazuh/wazuh-indexer:4.8.2@sha256:9e9ae4157d71e3f0b6120a93eb6c21aac247a0e962c24732e4f37652276af23b |
| `wazuh-manager` |  | ready-made image wazuh/wazuh-manager:4.8.2@sha256:ae4bef121658fe2868914fe20a8ebd25ee6a4378df56b3e59e6e40ec5976e0a0 |
| `weaviate` |  | ready-made image cr.weaviate.io/semitechnologies/weaviate:1.25.4 |
| `woodpecker-agent` |  | ready-made image woodpeckerci/woodpecker-agent:latest@sha256:d95ac8a778881709c05d2ec931577e278447cc4097fd31122955c169d264b7e4 |
| `woodpecker-server` |  | ready-made image woodpeckerci/woodpecker-server:latest@sha256:ed8cdc14dad4488d595786373ffbf5c7eea2de9ae183e97fd40308e486cb94a9 |
| `zot` |  | ready-made image ghcr.io/project-zot/zot-linux-amd64:latest@sha256:95a837a0afacf5b7edc0c92493f04beee6891989b8d2fd50a00cf65a1e6d4fd5 |

## Healthy

| Service | Port | Detail |
|---|---:|---|
| `analytics-service` | 8016 | 9 endpoints |
| `api-gateway` | 8003 | 3 endpoints |
| `artifactory-service` | 8047 | 6 endpoints |
| `audit-service` | 8025 | 10 endpoints |
| `backup-service` | 8078 |  |
| `basement` | 8068 | 7 endpoints |
| `blender-worker` | 8050 | 3 endpoints |
| `cache-service` | 8023 | 6 endpoints |
| `cdn-service` | 8028 | 6 endpoints |
| `chaos-party` | 8079 | 10 endpoints |
| `config-service` | 8024 | 7 endpoints |
| `cron-service` | 8021 | 6 endpoints |
| `cryptex` | 8053 | 8 endpoints |
| `deepagents-orchestrator-service` | 8037 | 14 endpoints |
| `devocity` | 8110 | 8 endpoints |
| `dspy-service` | 8098 | 8 endpoints |
| `email-service` | 8018 | 7 endpoints |
| `fabulousa-service` | 8048 | 5 endpoints |
| `ffmpeg-worker` | 8052 | 5 endpoints |
| `files-service` | 8014 | 12 endpoints |
| `gbrain-bridge` | 8030 | 9 endpoints |
| `geo-service` | 8027 | 6 endpoints |
| `haystack-service` | 8097 | 6 endpoints |
| `health-aggregator` | 8029 | 10 endpoints |
| `hive-service` | 8051 |  |
| `ice-box-service` | 8046 | 6 endpoints |
| `identity-service` | 8015 | 9 endpoints |
| `imaginarium` | 8064 | 7 endpoints |
| `imind` | 8075 | 9 endpoints |
| `infinity-admin` | 8044 | 34 endpoints |
| `infinity-ai` | 8009 | 9 endpoints |
| `infinity-auth` | 8005 | 20 endpoints |
| `infinity-bridge` | 8070 |  |
| `infinity-one` | 8043 | 14 endpoints |
| `infinity-portal` | 8042 | 19 endpoints |
| `infinity-shards` | 8045 | 9 endpoints |
| `infinity-void` | 8002 | 6 endpoints |
| `infinity-ws` | 8004 | 4 endpoints |
| `lab-service` | 8066 | 5 endpoints |
| `langchain-integration-service` | 8036 | 13 endpoints |
| `ledger-service` | 8032 | 8 endpoints |
| `library-service` | 8067 | 5 endpoints |
| `litellm-service` | 8049 | 6 endpoints |
| `llamaindex-service` | 8096 | 6 endpoints |
| `mlflow-service` | 8039 | 19 endpoints |
| `model-router-service` | 8033 | 8 endpoints |
| `monitoring` | 8007 | 14 endpoints |
| `notifications` | 8008 | 9 endpoints |
| `observatory` | 8065 | 7 endpoints |
| `orders-service` | 8012 | 7 endpoints |
| `payments-service` | 8013 | 7 endpoints |
| `products-service` | 8011 | 10 endpoints |
| `queue-service` | 8022 | 7 endpoints |
| `rate-limit-service` | 8026 | 7 endpoints |
| `resonate` | 8076 | 9 endpoints |
| `sashas-photo-studio` | 8062 | 9 endpoints |
| `search-service` | 8017 | 6 endpoints |
| `sentinel-station-service` | 8041 | 15 endpoints |
| `skills-benchmark-service` | 8035 | 10 endpoints |
| `sms-service` | 8019 | 6 endpoints |
| `storage-service` | 8020 | 16 endpoints |
| `swarm-coordinator-service` | 8109 | 3 endpoints |
| `taimra` | 8074 | 8 endpoints |
| `tateking` | 8061 | 10 endpoints |
| `the-academy` | 8056 | 13 endpoints |
| `the-dutchy` | 8057 | 9 endpoints |
| `the-grid` | 8010 | 7 endpoints |
| `the-lab` | 8055 | 12 endpoints |
| `the-studio` | 8069 | 10 endpoints |
| `topology-service` | 8031 | 12 endpoints |
| `townhall-enforcer` | 8112 |  |
| `tranc3-ai` | 8001 | 9 endpoints |
| `tranc3-backend` | 8000 | 318 endpoints |
| `tranceflow` | 8059 | 4 endpoints |
| `tranquility` | 8077 | 10 endpoints |
| `triposr-worker` | 8111 | 2 endpoints |
| `turings-hub-service` | 8058 | 7 endpoints |
| `users-service` | 8006 | 11 endpoints |
| `vault-service` | 8038 | 12 endpoints |
| `vrar3d` | 8060 | 5 endpoints |
| `warp-radio` | 8073 | 4 endpoints |
| `warp-tunnel` | 8072 | 4 endpoints |
| `workflow-engine-service` | 8034 | 12 endpoints |
