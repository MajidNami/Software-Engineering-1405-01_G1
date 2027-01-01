# Writing documents

Documents in this repository are written in Markdown so they are reviewed like code and every changed line stays in the history.

## Style

- Put IDs, file names, paths, commands and code in backticks, for example `FR-01.2` or `services/s4/`. This keeps them searchable and keeps mixed right-to-left and left-to-right text in order.
- Prefer tables to long lists.
- Write each requirement as a single sentence with a single behavior.

## IDs and references

| Item | ID in the team's document | Reference from another document |
| --- | --- | --- |
| User story | `US-01` | `S4:US-01` |
| Functional and non-functional requirement | `FR-01.2`, `NFR-01.1` | `S4:FR-01.2` |
| Assumption, decision, open question | `AS-01`, `DE-01`, `OQ-01` | `S4:OQ-01` |
| Cross-service need | `N-01` | `S2:N-01` |
| Architecture decision | `ADR-001` | `S4:ADR-001` |

IDs from the Phase 3 document never change. An ID is never reused; a removed requirement stays in the document marked as removed. In a service with two teams, the prefix is the team code, for example `S5A:FR-02.1`.

## Front matter

Each main team document starts with front matter like this:

```yaml
---
team: S4
doc: srs
version: "1.0"
---
```

After the baseline, every requirement change increases the version and adds a row to the change history table.

## Diagrams

Diagrams are written in [Mermaid](https://mermaid.js.org/) inside the document, and GitHub renders them. Diagram images are not accepted because they cannot be reviewed like text. The UML diagrams of Phase 5 are the exception: they are drawn in Enterprise Architect and submitted on Courses, not here. Example state model:

````markdown
```mermaid
stateDiagram-v2
    [*] --> Pending: submit proposal (FR-02.1)
    Pending --> Published: reviewer approves (FR-02.2)
    Pending --> Rejected: reviewer rejects with a reason (FR-02.3)
    Rejected --> Pending: edit and resubmit (FR-02.4)
    Published --> [*]
```
````

Sequence (`sequenceDiagram`), class (`classDiagram`) and entity-relationship (`erDiagram`) diagrams are written the same way.

## Automated checks

`python scripts/se.py check` verifies the front matter and required sections of `srs.md`, the cross-service needs table and the internal links of all documents. CI also runs markdownlint on changed documents; its findings are warnings only.
