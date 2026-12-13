# Shared contract components

This folder holds the parts that every contract uses in the same way, so no service has to design them again:

| Component | Purpose |
| --- | --- |
| Entity reference | A uniform way to point to an entity owned by another service, such as a place in C1 or a heritage site in S7 |
| Event envelope | A uniform format for the events services publish after their data changes |
| User identity | How a service receives the identity of the signed-in user from the core |
| Error format | A uniform structure for error responses across all APIs |

These components are maintained by the course staff, and team contracts reference them with `$ref`.
