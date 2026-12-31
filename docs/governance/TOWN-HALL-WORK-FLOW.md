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

```bash
docker compose -f docker-compose.production.yml up -d cranbania townhall-enforcer
CRANBANIA_API_KEY=<key> python scripts/townhall_import.py
```

`CRANBANIA_API_KEY` and `CRANBANIA_CRON_SECRET` must be set in the environment.
The import can be re-run at any time: it adds only what is new and never edits or
deletes a card.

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
