---
team: {{code}}      # filled in by the course staff
doc: srs
version: "1.0"      # 1.0 is the Phase 3 document; every later change raises it (section 11)
---

# Software Requirements Specification — {{code}} {{name_en}}

<!--
How to fill in this file
- Each section names the part of the Phase 3 document that moves into it. Move that content together with the fixes your coach asked for.
- Keep every Phase 3 ID unchanged: US-01, FR-01.2, NFR-01.1, AS-01, DE-01, OQ-01. To point to another team's item, put its team code first: S4:FR-01.2, S2:N-03.
- Keep the numbered section headings (##) and the table header rows exactly as they are; `python scripts/se.py check` and CI check them. The content can be in Persian or English.
- The Phase 3 member list, meeting reports, contribution table and AI statement do not go into this file.
- Writing rules for IDs, tables and diagrams: docs/guides/writing.md.
- Comments like this one are not shown on GitHub. You can keep them or delete them.
-->

## 1. Introduction

### 1.1 Purpose

<!-- Two or three sentences: which service this document specifies and who relies on it (your team, the teams that depend on your service, your coach). -->

### 1.2 Service boundary

<!-- From Phase 3: the service boundary table. Every "We do not own" item names the owning service. Every "We provide to others" item appears in at least one user story or functional requirement. The service README has the same table; keep the two identical. -->

| Part | Items |
| --- | --- |
| We own | |
| We do not own (with the owning service) | |
| We provide to others | |

### 1.3 Out of scope

<!-- From Phase 3: the out-of-scope (Won't) list. What your team deliberately does not build this term, one item per line, with the reason. -->

- …

### 1.4 Glossary

<!-- From Phase 3: the glossary. Each term has one meaning throughout the document. A term that belongs to another service's data uses that service's definition and names it in "Defined by". -->

| Term | Definition | Defined by |
| --- | --- | --- |

### 1.5 References

<!-- The documents this specification relies on: the Phase 2 service description, the specifications of the services you depend on, and any other source you cite. -->

- …

## 2. Overall description

### 2.1 Background and need

<!-- From Phase 3: scenario, "background and need". The place of the service in the whole system, the problem it solves and who benefits from it. -->

### 2.2 Problem domain

<!-- From Phase 3: scenario, "problem domain". The roles that use the service, including other services that call it, followed by the main data, processes and limits. User stories use only the roles listed here. -->

| Role | Description |
| --- | --- |

### 2.3 Operational scenario

<!-- From Phase 3: scenario, "operational scenario". One real situation told as a short narrative: who the user is, what they want, what they do and what the result is. It shows at least one moment where the service gets data from, or gives data to, another service. Every important step appears in at least one user story. -->

### 2.4 Requirement sources

<!-- From Phase 3: information gathering. One row for the Phase 2 description, each case study and each interview. Name interviewees only as "User 1", "User 2". The Source field of each user story refers to a row of this table. -->

| Source | Type | Summary | Needs found |
| --- | --- | --- | --- |

## 3. User stories

<!--
From Phase 3: user stories. At least 8 stories that cover the three main work areas of the Phase 2 description and at least two roles. Copy the block below for each story.
- Goal: "As a <role>, I want <action> so that <benefit>". Split a story that joins two actions with "and".
- Flows: number the main steps. Number each exception flow after the step it leaves, such as 2a.
- Acceptance criteria: at least two, in Given-When-Then form. At least one covers an abnormal case, and every exception flow has one.
- Priority: Must, Should or Could. Source: a row of section 2.4.
-->

### US-01: Title

| Field | Value |
| --- | --- |
| Actor | |
| Goal | As a …, I want … so that … |
| Priority | |
| Dependencies | |
| Source | |

**Main flow**

1. …

**Exception flows**

- 2a. …

**Acceptance criteria**

1. Given …, when …, then …

## 4. State model

<!-- From Phase 3: the state model. Name the main entity of the service, then list every transition. The list of states is closed: every outcome, including failure and cancellation, has a name, and every state can be reached. Every row is covered by at least one functional requirement. A Mermaid state diagram may follow the table (docs/guides/writing.md). -->

Main entity: …

| Current state | Trigger | Next state | Requirement |
| --- | --- | --- | --- |

## 5. Functional requirements

<!--
From Phase 3: functional requirements. Copy the block below for each requirement and number it after the story it comes from: FR-01.1 and FR-01.2 come from US-01.
- Description: one sentence with SHALL or SHALL NOT, in one of the four EARS patterns: "The service SHALL …", "WHEN …, the service SHALL …", "WHILE …, the service SHALL …", "IF …, THEN the service SHALL …".
- One behavior per requirement. Words such as fast, appropriate or user-friendly cannot be tested; do not use them.
- Verification: Test, Demonstration, Inspection or Analysis.
-->

### FR-01.1: Title

| Field | Value |
| --- | --- |
| Description | |
| Trigger | |
| Preconditions | |
| Postconditions | |
| Inputs | |
| Outputs | |
| Priority | |
| Verification | |
| Related story | |

## 6. Non-functional requirements

<!--
From Phase 3: non-functional requirements, including constraints. Copy the block below for each requirement.
- Type: a quality characteristic such as Performance, Reliability, Security or Usability, or Constraint.
- Fit criterion: the condition that shows the requirement is met. For a quality it is usually a number, chosen for the real size of this course's system.
- The set includes at least: the behavior when a service you depend on is slow or unavailable, who may access which data and actions, how long personal data is kept (if the service keeps any), and the R&D question of the service as a measurable requirement.
-->

### NFR-01.1: Title

| Field | Value |
| --- | --- |
| Type | |
| Description | |
| Fit criterion | |
| Verification | |
| Rationale | |
| Priority | |
| Related story or source | |

## 7. Cross-service needs

<!--
From Phase 3: the cross-service needs table, with one new first column for the need ID (N-01, N-02, …). An ID is unique in this file and is never reused.
- Provider: the service or team code from catalog/services.yaml, such as S5 or C1.
- When needed: at request time, or on every change in the provider.
- Behavior when unavailable: stop and inform the user (fail-closed), or continue with less data (graceful degradation), and how.
- In Phase 2 description: Yes, or New need.
Other teams refer to a row as <your code>:N-01. In Phase 4, each row becomes one request in the coordination forum on Courses.
-->

| ID | Provider | Data or capability | When needed | Related to | Behavior when unavailable | In Phase 2 description |
| --- | --- | --- | --- | --- | --- | --- |

## 8. Traceability matrix

<!-- From Phase 3: the traceability matrix, one row per user story. A requirement that reaches no story or source, a story with no requirement and a story with no source must be reviewed or removed. The last column lists IDs from section 7. -->

| Story | Source | Functional requirements | Non-functional requirements | Cross-service needs |
| --- | --- | --- | --- | --- |

## 9. Validation

<!-- From Phase 3: validation results, one row for each problem found. Check is one of: validity, consistency, completeness, realism, verifiability, belongs to this service, single behavior. -->

| Check | Item | Problem found | Fix |
| --- | --- | --- | --- |

## 10. Assumptions, decisions and open questions

<!-- From Phase 3: the AS, DE and OQ table. Follow-up holds how an assumption will be confirmed, the reason for a decision, or who answers an open question and its status. A requirement that relies on one of these rows names its ID. -->

| ID | Type | Description | Related to | Follow-up |
| --- | --- | --- | --- | --- |

## 11. Change history

<!-- One row per version. After 1.0, every change raises the version in the front matter and names the IDs it changed, so dependent teams can see it. A removed requirement keeps its ID and block and is marked as removed. -->

| Version | Change | Reason |
| --- | --- | --- |
| 1.0 | Baseline from the Phase 3 document | — |
