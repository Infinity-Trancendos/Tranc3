# Town Hall work flow

How work is recorded and held to account. The board is CranBania
(`workers/cranbania`, port 8071); the rules are in `workers/townhall-enforcer`.

## The flow

```
register or failing service -> import -> backlog -> planning -> in progress -> review -> done
                                                                  ^                        |
                                                                  +--- no evidence --------+
```

## Start it

On any one computer with Docker, from the repository folder:

```bash
git submodule update --init workers/cranbania
export CRANBANIA_API_KEY=$(openssl rand -hex 32)
export CRANBANIA_CRON_SECRET=$(openssl rand -hex 32)
docker compose -f docker-compose.townhall.yml up -d --build
pip install pydantic pyyaml
python scripts/townhall_import.py
```

The board is at http://localhost:8071. Keep the two values somewhere safe: the
same ones are needed to start it again. The import can be re-run at any time: it
adds only what is new and never edits or deletes a card.

## IDs

| Prefix | What it is | Derived from |
|---|---|---|
| `TSK-` | An open item from a register | source file and wording |
| `ISS-` | A service failing the fleet check | service name and result |

## What is enforced

| Rule | What happens |
|---|---|
| Done needs a comment starting `Evidence:` | The card goes back to review |
| Work in progress or review needs an owner | Flagged on the card |
| SLA due date passed | Flagged on the card |
| In progress and unchanged for 14 days | Flagged on the card |

A pass runs every 15 minutes (`ENFORCE_INTERVAL_SECONDS`). Each is appended to
`/data/enforcement.jsonl`, and the latest is at `/report`.

## Frameworks

| Framework | Where it lives |
|---|---|
| Agile / Kanban | Columns, story points, sprints and epics on the board |
| ITIL / ITSM | Incident and change cards with SLA timers; `src/townhall/itsm.py` |
| PRINCE2 | `prince2Stage` on each card; stage gates with evidence in `src/townhall/plm.py` |

## Limits

- The evidence rule checks that evidence is written, not that it is true.
- Anyone who can reach the board can **read** it: CranBania protects writes only.
  The compose file limits `/townhall` to `TOWNHALL_ALLOWED_CIDRS` (default: this
  machine). Do not widen that until a sign-in sits in front of it.
- The board is a single JSON file; back up its volume.
