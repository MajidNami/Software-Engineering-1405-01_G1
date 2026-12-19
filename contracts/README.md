# Contracts

Each service publishes its API in a folder named after its team code, and other services rely only on that contract.

| Path | Contents |
| --- | --- |
| `contracts/<folder>/openapi.yaml` | The API in OpenAPI 3.1 |
| `contracts/<folder>/CHANGELOG.md` | What changed in each version, and the related issues |
| `contracts/<folder>/consumers.yaml` | Teams that use this contract and their requests |
| [`_shared/`](_shared/) | Parts shared by all contracts, their rules and a complete example |

A team's contract folder is created with its first publication. The C1 and C2 contracts are maintained by the course staff. In a service with two teams, each team has its own contract.

## From request to agreement

1. The consumer opens one **Contract request** issue for each row of the cross-service needs table in its `srs.md`. The team labels are added automatically.
2. Both teams discuss the request in that issue, and post the results of their meetings there too.
3. The provider publishes its contract with a PR to its folder. Each new version raises the version number in `openapi.yaml` and updates `CHANGELOG.md` and `consumers.yaml`. The PR description mentions the issues it answers, such as `Refs #31`.
4. Consumers read the new version and comment in the issue.
5. When both teams agree, the provider writes a short summary of the agreement in the issue, and the consumer confirms it there. The provider marks that version as agreed in `CHANGELOG.md` and closes the issue. A request the provider cannot accept is closed with the reason.

Example `consumers.yaml`:

```yaml
consumers:
  - team: S1
    needs: [S1:N-05, S1:N-06]
    issues: [31, 32]
```

## Versions

| Version | Meaning |
| --- | --- |
| `0.1.0`, `0.2.0`, … | Drafts. The contract changes after each review, and each change is recorded in `CHANGELOG.md`. |
| Agreed version | The draft both teams accepted, marked as agreed in `CHANGELOG.md` at the end of Phase 4. |
| `1.0.0` | Final, published in Phase 5. From then on, a change that breaks consumers needs a **Contract change request** issue and their approval. |

## Mocks

`python scripts/se.py mock s5a` runs a mock of the published S5A contract on S5A's port. The mock answers with the examples written in the contract, so a consumer can build and test its code before the provider's service is ready.

## Automated checks

CI checks every changed `openapi.yaml` with Spectral using [`.spectral.yaml`](.spectral.yaml). An invalid contract blocks the merge.
