# Glossary

Terms with the same meaning across all services. Service-specific terms belong in the glossary section of that service's requirements document.

| Term | Meaning in this project |
| --- | --- |
| Service | An independent part of the system with its own data, API and database, built by one team |
| Service boundary | The data and decisions that belong to exactly one service |
| Provider | A service that supplies data or a capability to another service |
| Consumer | A service that uses data or a capability of another service |
| Contract | The published description of a service's API, in OpenAPI, that other services rely on |
| Cross-service need | Data or a capability one service needs from another; identified as `N-01`, `N-02`, … |
| Breaking change | A contract change that stops an existing consumer from working |
| Event | A message a service publishes after its data changes so that other services can react |
| Mock | A stand-in server generated from a contract that answers until the real service is ready |
| Baseline | A version of a document or contract that can change only through a change request |
| Impact analysis | An assessment of which requirements, contracts and services a change affects |
| Architecture decision record (ADR) | A short document recording an important design decision, its options and consequences |
| Integration Day (ID) | A checkpoint where services run and are tested together (ID-1 to ID-4) |
| Pull request (PR) | A request to merge a branch into `main`, reviewed before merging |
| Code owner | The team whose approval is required for changes to its folder (`.github/CODEOWNERS`) |
