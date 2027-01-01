# System overview

The system is built from independent services, and each service is owned by a student team. The list of services and teams is in the [root README](../../README.md).

## Principles

- **Data ownership.** Each service owns its database, and no data is shared between services. Data owned by another service is available only through that service's API or events.
- **Contracts.** Each service publishes its API as an OpenAPI document in `contracts/`. Other services depend only on the published contract, never on the provider's code. Until a service is ready, a mock generated from its contract stands in for it.
- **Independent runtime.** Each team has its own container, dependencies and database, so a library choice or dependency change in one team never blocks another.
- **Staff-maintained services.** Facilities & Transportation (C1) and Encyclopedia (C2) exist in this repository only as contracts and mocks maintained by the course staff.

## Runtime

```mermaid
flowchart LR
    user([User]) --> gw[Gateway<br/>localhost:8000]
    gw --> core[Core<br/>sign-in and home page]
    gw -->|/s4/| s4[S4]
    gw -->|/s5a/| s5a[S5A]
    s4 --> db4[(S4 database)]
    s5a --> db5[(S5A database)]
    s4 -. API or event .-> s5a
```

| Concern | Approach |
| --- | --- |
| Address | Users see a single address; the gateway routes each path to its service container, for example `/s4/` to S4 |
| Sign-in | The core handles sign-in, and services get the user's identity from the core |
| Database | Defined in each service's own `compose.yaml` |
| Look and feel | A shared UI package (Vazirmatn font, right-to-left layout) installed in the service template |
| Local runs | `python scripts/se.py up` for the whole system, `python scripts/se.py up s4` for one service; see the [guide](../guides/local-run.md) |

The gateway, the core and the shared UI package live in [`platform/`](../../platform/), where the course staff publish them before Phase 6. Until then, each service is opened on its own port. Each team's local port is listed in the catalog: teams from `9101`, mocks of staff-maintained services from `9121`.

## Architecture decisions

Decisions that affect the whole system are recorded in [`adr/`](adr/). Decisions inside one service go in that service's `docs/design/` folder.
