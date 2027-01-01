# Contracts

Each service publishes its API in a folder named after its team code, and other services rely only on that contract.

| Path | Contents |
| --- | --- |
| `contracts/<folder>/openapi.yaml` | The API in OpenAPI 3.1 |
| `contracts/<folder>/CHANGELOG.md` | What changed in each version |
| `contracts/<folder>/consumers.yaml` | Teams that use this contract and the needs it answers |
| [`_shared/`](_shared/) | Parts shared by all contracts, their rules and a complete example |

A team's contract folder is created with its first publication. The C1 and C2 contracts are maintained by the course staff. In a service with two teams, each team has its own contract.

## From request to agreement

Requests and discussions take place in the service coordination forum on Courses, and the results are recorded here.

1. For each row of the cross-service needs table in its `srs.md`, the consumer posts one request under the provider's post in the forum.
2. Both teams discuss the request there, and post the results of their meetings there too.
3. The provider publishes its contract with a PR to its folder. Each new version raises the version number in `openapi.yaml` and updates `CHANGELOG.md` and `consumers.yaml`. After the merge, the provider replies in the forum with the version and the requests it accepted, changed or rejected.
4. Consumers check the new version, and confirm it under their request or say what is missing.
5. When the consumers accept a version, the provider marks it as agreed in `CHANGELOG.md`.

Example `consumers.yaml`:

```yaml
consumers:
  - team: S1
    needs: [S1:N-05, S1:N-06]
```

## Versions

| Version | Meaning |
| --- | --- |
| `0.1.0`, `0.2.0`, … | Drafts. The contract changes after each review, and each change is recorded in `CHANGELOG.md`. |
| Agreed version | The draft both teams accepted, marked as agreed in `CHANGELOG.md` at the end of Phase 4. |
| `1.0.0` | Final, published in Phase 5. From then on, the contract changes only when an error or a missing part blocks a team. The reason is given in the forum, and the provider's coach approves the change. A change that breaks consumers also needs their approval. |

## Mocks

`python scripts/se.py mock s5a` runs a mock of the published S5A contract on S5A's port. The mock answers with the examples written in the contract, so a consumer can build and test its code before the provider's service is ready.

## Automated checks

CI checks every changed `openapi.yaml` with Spectral using [`.spectral.yaml`](.spectral.yaml). An invalid contract blocks the merge.
