# Services

Each team has one folder named after its team code (`s4`, or `s5a` and `s5b` for a service with two teams). The service's documents and code live side by side in that folder, and only the owning team changes it.

| Path | Contents | From phase |
| --- | --- | --- |
| `README.md` | Team details (from the catalog), purpose, service boundary and run commands | P4 |
| `docs/srs.md` | Software requirements specification, converted from the Phase 3 document | P4, week 1 |
| `docs/design/` | Architecture decisions (ADRs) and the data model from P4; diagrams, quality scenarios and test plan from P5 | P4 |
| `docs/changes/` | Impact analysis of each controlled change | P6 |
| `docs/validation/` | Results of user-journey tests, usability tests and the R&D question | P7 |
| `src/`, `tests/` | Service code and tests | P4 |
| `Dockerfile`, `compose.yaml`, `.dockerignore`, `.env.example` | Running the service and its database | P4 |

[`_template/`](_template/) is a ready-to-run Django service skeleton. Any stack that meets the [Docker contract](../docs/guides/docker.md) is welcome. `python scripts/se.py new-service <folder>` copies it into a team folder without overwriting existing files. Document templates are in [`docs/templates/`](../docs/templates/).
