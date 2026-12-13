# Contracts

Each service publishes its API in a folder named after its team code, and other services rely only on that contract.

| Path | Contents |
| --- | --- |
| `contracts/<folder>/openapi.yaml` | API description in OpenAPI 3 |
| `contracts/<folder>/CHANGELOG.md` | Changes in each version and the issues that led to them |
| `contracts/<folder>/consumers.yaml` | Teams that use this contract and the need each one has |
| [`_shared/`](_shared/) | Parts shared by all contracts |

A team's contract folder is created with its first publication. The C1 and C2 contracts are maintained by the course staff. In a service with two teams, each team has its own contract; if both teams agree on an identical contract, it is simply published in both folders.

## From request to publication

1. The consumer opens a **Contract request** issue. The `provider:` and `consumer:` labels are added automatically.
2. Both teams discuss the request in that issue. Summaries of in-person meetings are posted there too.
3. The provider publishes the contract with a PR to its folder: the version in `openapi.yaml` is increased, `CHANGELOG.md` and `consumers.yaml` are updated, and the PR description links the accepted requests with `Closes #…`. A rejected request is closed with a reason.
4. After the merge, any team can run a mock of that version: `python scripts/se.py mock s5a`.

Example `consumers.yaml`:

```yaml
consumers:
  - team: S2
    needs: [S2:N-03]
    issue: 14
```

## Versioning

Contracts follow [Semantic Versioning](https://semver.org/). During Phase 4, versions are `0.x` and the contract can change freely. Version `1.0` is published at the second Integration Day (ID-2). From then on, a breaking change requires a **Contract change request** issue and the approval of the consuming teams.

## Automated checks

CI lints every changed `openapi.yaml` with Spectral using the rules in [`.spectral.yaml`](.spectral.yaml). Errors block the merge.
