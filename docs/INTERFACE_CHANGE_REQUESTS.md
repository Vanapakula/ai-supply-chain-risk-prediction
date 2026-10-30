# Interface Change Requests

| Field | Value |
|---|---|
| Version | 1.0 |
| Status | Living document |
| Owner | Integration lead (coordinator) |
| Last updated | 2026-10-22 |

Protocol (master prompt §6.5, ADR-014): when a subagent needs a change to a contract outside its write scope — `docs/openapi.json`, `backend/app/models.py`, `backend/app/schemas.py`, Alembic migrations, lockfiles, shared frontend types (`frontend/src/api/schema.d.ts`), or `Plan.md` — it does **not** edit that contract. It files an ICR here. The integration lead reviews the impact, decides, and then implements or routes the change. Schema, contract, shared-type, and migration changes are serialised.

## Entry Template
```markdown
### ICR-NNN: <short title>
- Requester (agent role):
- Date:
- Contract affected: (e.g. docs/openapi.json → GET /api/suppliers/{supplier_id}; backend/app/schemas.py SupplierDetail)
- Requested change:
- Reason / requirement IDs:
- Impact (consumers, migrations, tests to update, backward compatibility):
- Decision: Pending | Approved | Approved with changes | Rejected
- Decided by / date:
- Implementation (paths, commit):
- Verification (tests run, contract test result):
- Status: Open | In progress | Done | Rejected
```

## Requests
_No entries yet._
