# Platform Service Review

Generated from repo state at `e31c73315`. Regenerate with
`python scripts/build_service_review.py`; CI checks freshness with `--check`.

## Where the estate stands

| State | Count | Meaning |
|---|---:|---|
| **INFRA** | 86 | third-party image — counted, not checked |
| **ORPHANED** | 3 | real code and a Dockerfile, nothing builds it |
| **RUNNING** | 89 | deployed and every applicable check passes |

## What is failing, by check

| Check | Services | Which |
|---|---:|---|
| not built by any compose service | 3 | `dimensional-nexus-service`, `gateway-service`, `optional-services-health` |

## Dimensionals — what is in scope, what is not

`Dimensionals/` holds 105 modules.
A concern is *in scope* when the shared core owns it; a *candidate* when two or
more services solve it independently; *out of scope* when exactly one service
does, because that is not shared code, it is that service's job.

| Concern | In core | Services doing it themselves | Verdict |
|---|:---:|---:|---|
| internal-secret verification | yes | 41 | IN SCOPE, NOT REACHING — in the core, but 41 service(s) implement it anyway |
| OTel worker setup | no | 35 | CANDIDATE — 35 services implement it independently, core has nothing |
| log sanitisation | yes | 2 | IN SCOPE, NOT REACHING — in the core, but 2 service(s) implement it anyway |
| path traversal guard | yes | 2 | IN SCOPE, NOT REACHING — in the core, but 2 service(s) implement it anyway |
| circuit breaker | yes | 1 | IN SCOPE, NOT REACHING — in the core, but 1 service(s) implement it anyway |
| token-bucket rate limit | no | 0 | ABSENT — nothing implements it |
| JWT verify | yes | 0 | IN SCOPE — in the core, nothing duplicating it |

### Why `internal-secret verification` is the first one to fix

41 services each write their own check, and they have not stayed
the same. `Dimensionals/security.py` already exposes a constant-time compare
that none of them import.

| Behaviour | Services |
|---|---:|
| constant-time (`compare_digest`) | 0 |
| timing-unsafe (`==` / `!=`) | 1 |
| **fails open when the secret is unset** | 0 |

## ORPHANED

### `dimensional-nexus-service`
- **not built by any compose service** —

### `gateway-service`
- **not built by any compose service** —

### `optional-services-health`
- **not built by any compose service** —

## Running clean

89 services pass every applicable check:

`analytics-service`, `api-gateway`, `artifactory-service`, `audit-service`, `backup-service`, `basement`, `blender-worker`, `bullmq-queue-service`, `cache-service`, `cdn-service`, `chaos-party`, `config-service`, `cranbania`, `cron-service`, `cryptex`, `deepagents-orchestrator-service`, `devocity`, `dspy-service`, `email-service`, `fabulousa-service`, `ffmpeg-worker`, `files-service`, `gbrain-bridge`, `geo-service`, `haystack-service`, `health-aggregator`, `hive-service`, `ice-box-service`, `identity-service`, `imaginarium`, `imind`, `infinity-admin`, `infinity-ai`, `infinity-auth`, `infinity-bridge`, `infinity-one`, `infinity-portal`, `infinity-shards`, `infinity-void`, `infinity-ws`, `lab-service`, `langchain-integration-service`, `ledger-service`, `library-service`, `litellm-service`, `llamaindex-service`, `mlflow-service`, `model-router-service`, `monitoring`, `nexus-ws-rs`, `notifications`, `observatory`, `orders-service`, `payments-service`, `products-service`, `queue-service`, `rate-limit-service`, `rate-limit-service-rs`, `remotion-render-service`, `resonate`, `sashas-photo-studio`, `search-service`, `sentinel-station-service`, `skills-benchmark-service`, `sms-service`, `storage-service`, `swarm-coordinator-service`, `taimra`, `tateking`, `the-academy`, `the-dutchy`, `the-grid`, `the-lab`, `the-studio`, `topology-service`, `townhall-enforcer`, `tranc3-ai`, `tranc3-backend`, `tranceflow`, `tranquility`, `triposr-worker`, `turings-hub-service`, `users-service`, `vault-service`, `vault-service-rs`, `vrar3d`, `warp-radio`, `warp-tunnel`, `workflow-engine-service`
