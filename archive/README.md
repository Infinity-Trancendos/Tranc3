# Archive

Legacy entry-point files moved here as part of TR3-003 API canonicalization.

| File | Archived | Successor |
|------|----------|-----------|
| `api_ecosystem.py` | 2026-06-06 | `src/routers/ecosystem.py` (included in `api.py`) |
| `api_enhanced.py` | 2026-06-06 | `src/routers/enhanced_capabilities.py` (included in `api.py`) |

## Canonical entry point

**`api.py`** is the single authoritative FastAPI application.
All routes from both archived files are registered in `api.py` via their respective routers.

Do not add new files here. Do not extend archived files.

## Removed lines kept for review (2027-01-01)

- [`2027-01-01-python-jose-removal.md`](2027-01-01-python-jose-removal.md)
- [`2027-01-01-unused-web-lines.md`](2027-01-01-unused-web-lines.md)
- [`2027-01-01-written-in-secrets.md`](2027-01-01-written-in-secrets.md)
- [`2027-01-01-nsa-broker-original.md`](2027-01-01-nsa-broker-original.md)
