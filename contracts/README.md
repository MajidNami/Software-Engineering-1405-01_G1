# Contracts

Each service publishes its API in a folder named after its team code, and other services rely only on that contract.

| Path | Contents |
| --- | --- |
| `contracts/<folder>/openapi.yaml` | API and events in OpenAPI 3.1 |
| `contracts/<folder>/CHANGELOG.md` | Changes in each version and the issues that led to them |
| `contracts/<folder>/consumers.yaml` | Teams that use this contract: their needs, issues and the events they receive |
| [`_shared/`](_shared/) | Parts shared by all contracts, their rules and a complete example |

A team's contract folder is created with its first publication. The C1 and C2 contracts are maintained by the course staff. In a service with two teams, each team has its own contract; if both teams agree on an identical contract, it is simply published in both folders.

## From request to agreement

1. The consumer opens one **Contract request** issue for each row of the cross-service needs table in its `srs.md`. The `provider:` and `consumer:` labels are added automatically.
2. Both teams discuss the request in that issue. Summaries of in-person meetings are posted there too.
3. The provider publishes draft versions (`0.1.0`, `0.2.0`, …) with a PR to its folder. Each PR raises the version in `openapi.yaml`, updates `CHANGELOG.md` and `consumers.yaml`, and links the requests it answers with `Refs #…`, which keeps the issues open. A request the provider cannot accept is closed with the reason.
4. After each merge, consumers try the new version with its mock and comment in the issue.
5. When a request is settled, the provider posts an **Agreement summary** comment in its issue: what was agreed in which operation or event, and what is still open. The consumer confirms it in the same issue.
6. The provider publishes `0.9.0`, the agreed version, with a PR that links the settled requests with `Closes #…`.

Example `consumers.yaml`:

```yaml
consumers:
  - team: S1
    needs: [S1:N-05, S1:N-06]
    issues: [31, 32]
    events: [lf.food.published]
```

`events` lists the events this team receives; the provider sends them to its `POST /events` endpoint (see [`_shared/README.md`](_shared/README.md#events)).

## Mocks

| Command | What it does |
| --- | --- |
| `python scripts/se.py mock s5a` | Runs a mock of the merged S5A contract on S5A's port |
| `python scripts/se.py mock s5a --spec services/s2/mocks/s5a.yaml` | Runs a temporary mock from a file the consumer wrote, on the same port |

The mock answers with the examples in the contract, so consumers do not build their own mock of a published contract. A temporary mock is only for a need with no published answer yet: the consumer writes a small OpenAPI file from the request issue in `services/<folder>/mocks/` and switches to the provider's mock once its contract is merged.

## Versioning

Contracts follow [Semantic Versioning](https://semver.org/).

| Version | Meaning |
| --- | --- |
| `0.1.0` to `0.8.x` | Drafts. The contract changes with each review, and every change is recorded in `CHANGELOG.md`. |
| `0.9.0` | Agreed with the consumers at the end of Phase 4. A change after this needs the consent of the consumers of the operation or event it touches, recorded in the related issue. |
| `1.0.0` | Final, published in Phase 5 together with the service's data model. From then on, a breaking change needs a **Contract change request** issue and the approval of the consuming teams. |

## Automated checks

CI lints every changed `openapi.yaml` with Spectral using the rules in [`.spectral.yaml`](.spectral.yaml). An invalid contract blocks the merge; naming and version warnings are reported only. The same rules are listed in [`_shared/README.md`](_shared/README.md#rules).
