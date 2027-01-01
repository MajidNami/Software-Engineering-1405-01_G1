# Data Model – S2 Group Trip Planner

## 1. Main Decisions

### Trip, members and invitations

S2 stores group trip information, trip membership and invitation records in its own PostgreSQL database.

Each trip has a unique identifier, destination, start date, duration and lifecycle status. The trip creator is also registered as the first member of the trip. The creator is represented through the `s2_trip_member` table with the role `Creator`; therefore, a separate creator identifier is not stored in `s2_trip`.

Trip members are identified internally by `trip_member_id` (UUID). The user identifier is stored as an external account identifier and does not have a foreign key to another service's database.

Invitations are stored separately from trip membership. An invitation can be sent using either a traveller's user ID or email address. An invitation starts with the status `Pending` and can become `Accepted`, `Rejected` or `Expired`.

Accepting a valid invitation creates a trip-member record and updates the invitation status in the same database transaction. Rejected or expired invitations do not create membership records.

The invitation validity period is seven days from `sent_at`. An invitation cannot be accepted after this period. A new invitation may be created after an earlier invitation has been rejected or expired, provided that the traveller is not already a member.

The database uses unique constraints to prevent duplicate membership and partial unique indexes to prevent multiple pending invitations for the same trip and recipient. Authorization rules, such as allowing only the trip creator to modify the core trip information or send invitations, are enforced at the application level.

### Shared places, preferences and voting

For US-03, S2 stores the association between a trip and an external place identifier, together with the preferences registered by trip members. Place details (such as the name and opening hours) are retrieved through the owning service's contract and are not copied into S2's database. Recommendations from S1 are not stored as shared places until a member selects a place. Before adding a new place, S2 validates its identifier and obtains the required information from the facilities and transport service (C1). If the required service is unavailable, the new place is not registered (FR-03.8).

Standard PostgreSQL constraints and transactions are sufficient for this part; no PostGIS feature is required solely for storing place references, preferences, votes or aggregation choices. Internal entity identifiers use UUID, consistent with the preliminary attendance design. The external place identifier is provisionally represented as TEXT; its exact type and canonical representation must match the agreed provider contract.

Each member may have one preference per shared place and one vote per poll. Poll options and votes are stored separately. Vote counts, group scores and satisfaction summaries are derived from the stored records rather than duplicated. Only the aggregation method selected for itinerary generation is persisted. Review ratings owned by S5 are separate from S2's member preferences and are not used in this aggregation.

The poll in this section refers to US-04 (voting on disputed shared places), not the separate replacement-itinerary approval process in US-08.

### Itinerary and rescheduling

The itinerary is versioned: every accepted change creates a new version, and each trip has at most one active version. A stop keeps the same `itinerary_stop_id` across versions, so attendance records stay valid; its time and duration are stored per version. The visit date comes from `starts_at`. Replacement proposals are kept apart from versions until a majority approves them (ties are decided by the creator). Data from C1, S3 and S6 is referenced by identifier only; travel time is read from C1 and not copied into these tables.

- A visit duration set by members is stored per shared place (`s2_visit_duration`); a place without one gets 90 minutes.
- Routes selected by the creator are stored in `s2_trip_route`, separately from the shared place list.
- Travel times are not persisted in S2 tables; they may be held in a temporary cache with limited validity (OQ-N3).
- Members may change their replacement vote until the deadline. Vote counts are updated after every change; the final result is decided at the deadline, over the members who voted.

### Attendance and review permission

The S2 service uses its own PostgreSQL database. Other services cannot access this database directly. Any data required by another service is provided through the agreed service contracts.

#### PostgreSQL Features

PostGIS is not required for the attendance and review-permission functionality. Attendance is reported by the trip member and does not rely on GPS coordinates or automatic location tracking, as specified in requirement FR-09.1 and assumption AS-F6.

Standard PostgreSQL features, including primary keys, foreign keys, unique constraints, check constraints, and transactions, are sufficient for these tables.

#### Data from Other Services

S2 stores only the identifiers of entities owned by other services. It does not create foreign keys to tables belonging to other services.

The review permission is managed by S2, while the actual review content and rating are managed by S5 (Reviews, Media & Trust). Therefore, S2 stores the permission information but does not store review text or rating values.

#### Attendance and Review Permission

Attendance records are stored in S2 and are the source of truth for whether a member has reported attendance at a particular itinerary stop.

After an attendance record is created, S2 creates a one-time review permission for the same member and stop. The permission is then made available to S5.

The permission lifecycle has four states:

- `pending_delivery`: The permission has been stored in S2, but its delivery to S5 has not yet been confirmed.
- `available`: The permission has been delivered and can be checked by S5.
- `consumed`: S5 has successfully checked and consumed the permission.
- `expired`: The permission's `expires_at` has passed before it was consumed. Expiration may be recorded by a background job or lazily during verification; in either case, an expired permission is never accepted.

A signing key has its own lifecycle (`active`, `retired` or `revoked`). Retired public keys remain published while any unexpired permission signed by them may still be presented. A revoked key is no longer trusted and must not be used to validate new permissions.

If S5 is unavailable, the permission remains stored in S2 and its delivery is retried later. Delivery attempts and retry information are stored so that a temporary failure does not result in losing the permission.

Each permission has a finite validity period. `expires_at` is assigned by S2 when the permission is issued; the permission is invalid at or after that timestamp. The validity period is a contract/configuration value to be agreed with S5, not a hard-coded assumption in this data model.

S2 issues a compact JWS/JWT for each permission and signs it with the private key associated with `signing_key_id`. The proposed algorithm is RS256. The JWT contains `iss=S2`, `aud=S5`, `sub` (the user identifier), `jti` (the permission UUID), `stop_id`, `place_id`, `iat`, `nbf` and `exp`. S2 publishes the matching public keys as a JWKS document. The private key is never stored in the application database; it is kept in a secret manager or protected deployment secret. The database stores only public-key metadata and the public JWK.

The signature proves that the permission was issued by S2 and that its claims were not altered; it does not, by itself, make the permission single-use. Single-use enforcement is performed by S2's database. S5 first validates the JWT signature using the S2 JWKS, checks `iss`, `aud`, `nbf` and `exp`, and then calls S2's authenticated consume endpoint with the permission ID and the identifiers from the verified claims. S2 checks that the stored permission is `available`, has not expired, and matches the member, stop and place. It then changes the state to `consumed` in one database transaction. A conditional update/row lock ensures that concurrent requests cannot consume the same permission twice. S5 may create the review only after S2 confirms successful consumption.

If S5 is unavailable during delivery, the permission remains `pending_delivery` and is retried. The original `expires_at` is not extended by delivery retries. If delivery cannot be completed before expiry, the permission becomes unusable and a new permission must not be silently issued for the same attendance unless the teams explicitly agree on a re-issuance policy.

#### Backup

The S2 PostgreSQL database must be included in the project's regular database backup process. The backup frequency, retention period, and restoration procedure should be agreed upon by the team and documented as part of the overall deployment plan.

## 2. ER Diagram

```mermaid
erDiagram
    S2_TRIP_PLACE ||--o| S2_VISIT_DURATION : has
    S2_TRIP_MEMBER ||--o{ S2_VISIT_DURATION : sets
    S2_TRIP ||--o{ S2_TRIP_ROUTE : selects
    S2_TRIP ||--|{ S2_TRIP_MEMBER : contains
    S2_TRIP ||--o{ S2_INVITATION : has
    S2_TRIP ||--o{ S2_TRIP_PLACE : contains
    S2_TRIP ||--o{ S2_POLL : has
    S2_TRIP ||--o| S2_AGGREGATION_CHOICE : selects
    S2_TRIP_PLACE ||--o{ S2_PREFERENCE : receives
    S2_TRIP_MEMBER ||--o{ S2_PREFERENCE : registers
    S2_POLL ||--|{ S2_POLL_OPTION : includes
    S2_TRIP_PLACE ||--o{ S2_POLL_OPTION : is_option
    S2_POLL_OPTION ||--o{ S2_POLL_VOTE : receives
    S2_TRIP_MEMBER ||--o{ S2_POLL_VOTE : casts
    S2_POLL |o--o| S2_POLL_OPTION : selects_winner
    S2_TRIP ||--o{ S2_ITINERARY_VERSION : has
    S2_TRIP ||--o{ S2_ITINERARY_STOP : has
    S2_TRIP_MEMBER ||--o{ S2_ITINERARY_VERSION : creates
    S2_ITINERARY_VERSION ||--o{ S2_VERSION_STOP : contains
    S2_ITINERARY_STOP ||--o{ S2_VERSION_STOP : scheduled_as
    S2_ITINERARY_VERSION ||--o{ S2_REPLACEMENT_PROPOSAL : base_of
    S2_ITINERARY_STOP ||--o{ S2_REPLACEMENT_PROPOSAL : closed_stop
    S2_REPLACEMENT_PROPOSAL ||--o{ S2_REPLACEMENT_STOP : proposes
    S2_ITINERARY_STOP ||--o{ S2_REPLACEMENT_STOP : proposed_as
    S2_REPLACEMENT_PROPOSAL ||--o{ S2_REPLACEMENT_VOTE : receives
    S2_TRIP_MEMBER ||--o{ S2_REPLACEMENT_VOTE : casts
    S2_TRIP_MEMBER ||--o{ S2_ATTENDANCE : records
    S2_ITINERARY_STOP ||--o{ S2_ATTENDANCE : has
    S2_ATTENDANCE ||--o| S2_REVIEW_PERMISSION : creates
    S2_REVIEW_SIGNING_KEY ||--o{ S2_REVIEW_PERMISSION : signs
    S2_ATTENDANCE {
        uuid attendance_id PK
        uuid trip_member_id FK
        uuid itinerary_stop_id FK
        timestamptz attended_at
    }
    S2_REVIEW_PERMISSION {
        uuid review_permission_id PK
        uuid attendance_id FK, UK
        varchar status
        timestamptz created_at
        timestamptz delivered_at
        timestamptz consumed_at
        uuid consume_request_id UK
        integer delivery_attempts
        timestamptz next_retry_at
        timestamptz expires_at
        varchar signing_key_id FK
    }
    S2_REVIEW_SIGNING_KEY {
        varchar signing_key_id PK
        varchar algorithm
        jsonb public_jwk
        varchar status
        timestamptz created_at
        timestamptz retired_at
        timestamptz revoked_at
    }
    S2_TRIP_PLACE {
        uuid trip_place_id PK
        uuid trip_id FK
        text place_id
    }
    S2_PREFERENCE {
        uuid trip_place_id PK, FK
        uuid trip_member_id PK, FK
        smallint interest_score
    }
    S2_POLL {
        uuid poll_id PK
        uuid trip_id FK
        timestamptz deadline
        integer quorum
        varchar status
        uuid winner_trip_place_id FK
    }
    S2_POLL_OPTION {
        uuid poll_id PK, FK
        uuid trip_place_id PK, FK
    }
    S2_POLL_VOTE {
        uuid poll_id PK, FK
        uuid trip_member_id PK, FK
        uuid trip_place_id FK
    }
    S2_AGGREGATION_CHOICE {
        uuid trip_id PK, FK
        varchar method
    }
    S2_TRIP {
        UUID trip_id PK
        TEXT destination
        DATE start_date
        SMALLINT duration_days
        VARCHAR status
    }
    S2_TRIP_MEMBER {
        UUID trip_member_id PK
        UUID trip_id FK
        TEXT user_id
        VARCHAR role
    }
    S2_INVITATION {
        UUID invitation_id PK
        UUID trip_id FK
        TEXT invited_user_id
        TEXT invited_email
        VARCHAR status
        TIMESTAMPTZ sent_at
    }
    S2_VISIT_DURATION {
        uuid trip_place_id PK, FK
        integer duration_minutes
        uuid set_by FK
        timestamptz updated_at
    }
    S2_TRIP_ROUTE {
        uuid trip_id PK, FK
        text route_id PK
        timestamptz added_at
    }
    S2_ITINERARY_VERSION {
        uuid itinerary_version_id PK
        uuid trip_id FK
        integer version_no
        varchar status
        uuid created_by FK
        timestamptz created_at
    }
    S2_ITINERARY_STOP {
        uuid itinerary_stop_id PK
        uuid trip_id FK
        text place_id
        text event_session_id
        text route_id
        timestamptz closed_at
    }
    S2_VERSION_STOP {
        uuid itinerary_version_id PK, FK
        uuid itinerary_stop_id PK, FK
        timestamptz starts_at
        integer duration_minutes
        boolean is_data_limited
    }
    S2_REPLACEMENT_PROPOSAL {
        uuid proposal_id PK
        uuid base_version_id FK
        uuid closed_stop_id FK
        varchar status
        timestamptz vote_deadline
        timestamptz created_at
    }
    S2_REPLACEMENT_STOP {
        uuid proposal_id PK, FK
        uuid itinerary_stop_id PK, FK
        timestamptz starts_at
        integer duration_minutes
    }
    S2_REPLACEMENT_VOTE {
        uuid proposal_id PK, FK
        uuid trip_member_id PK, FK
        boolean is_approved
        timestamptz voted_at
    }
```

## 3. Table Descriptions

### s2_trip
**Description:**

Stores the core information about a group trip, including its destination, start date, duration and current lifecycle status (US-01).

| Column | Type | Constraint | Description |
|---|---|---|---|
| trip_id | UUID | Primary Key, NOT NULL | Unique identifier of the trip. |
| destination | TEXT | NOT NULL | Destination of the group trip. |
| start_date | DATE | NOT NULL | Planned starting date of the trip. |
| duration_days | SMALLINT | NOT NULL, CHECK (duration_days BETWEEN 1 AND 14) | Number of days in the trip. |
| status | VARCHAR(20) | NOT NULL, CHECK | Current lifecycle state of the trip: `In planning`, `Planned`, `In progress` or `Ended`. |

**Additional constraints and validation:**

- `trip_id` is the primary key and uniquely identifies each trip.
- The destination must not be empty or contain only whitespace.
- The start date must be provided and must not be in the past when the trip is created.
- The duration must be between 1 and 14 days, inclusive.
- The initial status of a newly created trip must be `In planning`.
- When a trip is created, the creator must also be registered in `s2_trip_member` with the role `Creator`.
- The trip record and the creator's membership record must be created in a single transaction.
- Only the trip creator may modify the destination, start date and duration.
- The trip status must follow the defined lifecycle transitions:
  - `In planning` → `Planned`
  - `Planned` → `In progress`
  - `Planned` → `Ended`
  - `In progress` → `Ended`
- The end date is not stored separately because it can be derived from `start_date` and `duration_days`.

**Sample data:**

| trip_id | destination | start_date | duration_days | status |
|---|---|---|---|---|
| a1000000-0000-4000-8000-000000000001 | Kashan | 2027-03-15 | 3 | In planning |
| a1000000-0000-4000-8000-000000000002 | Isfahan | 2027-04-10 | 4 | Planned |

**Requirement Traceability**

| Requirement | Related table / design decision |
|---|---|
| FR-01.1 – Create a group trip | `s2_trip`; stores destination, start date, duration and initial status. |
| FR-01.2 – Register the creator as a member | Creator is registered in `s2_trip_member` with role `Creator`. |
| FR-01.3 – Show trip information | Trip ID, destination, duration and status are retrieved from `s2_trip`; member count is derived from `s2_trip_member`. |
| FR-01.4 – Reject invalid trip information | Application-level validation and duration CHECK constraint. |

---

### s2_trip_member
**Description:**

Stores the members participating in each group trip. Each member is associated with one trip and has a role indicating whether they are the creator or a regular member (US-01, US-02).

| Column | Type | Constraint | Description |
|---|---|---|---|
| trip_member_id | UUID | Primary Key, NOT NULL | Unique identifier of the membership record. |
| trip_id | UUID | Foreign Key, NOT NULL | References the trip in `s2_trip.trip_id`. |
| user_id | TEXT | NOT NULL | External identifier of the user account. It is not a foreign key to another service's database. |
| role | VARCHAR(16) | NOT NULL, CHECK | Role of the user in the trip: `Creator` or `Member`. |

**Additional constraints and validation:**

- Each membership record belongs to exactly one trip.
- A unique constraint must be defined on `(trip_id, user_id)` to prevent the same user from becoming a member of the same trip more than once.
- Each trip must have exactly one creator.
- A partial unique index must be defined on `trip_id` for rows where `role = 'Creator'`, preventing more than one creator per trip.
- When a trip is created, its creator must be registered as the first member with the role `Creator`.
- When an invitation is accepted successfully, the invited traveller must be registered with the role `Member`.
- The acceptance of an invitation and the creation of the corresponding membership record must be performed in a single transaction.
- A rejected or expired invitation must not create a membership record.
- A user who is already a member of a trip cannot be registered again in that trip.
- Only the trip creator may modify the destination, start date and duration of the trip.
- The `user_id` is an external account identifier. Its exact type and canonical format must be aligned with the identity/account service or the team's agreed user identifier definition.

**Sample data:**

| trip_member_id | trip_id | user_id | role |
|---|---|---|---|
| b1000000-0000-4000-8000-000000000001 | a1000000-0000-4000-8000-000000000001 | user-101 | Creator |
| b1000000-0000-4000-8000-000000000002 | a1000000-0000-4000-8000-000000000001 | user-102 | Member |
| b1000000-0000-4000-8000-000000000003 | a1000000-0000-4000-8000-000000000001 | user-103 | Member |
| b1000000-0000-4000-8000-000000000004 | a1000000-0000-4000-8000-000000000002 | user-104 | Creator |

**Requirement Traceability**

| Requirement | Related table / design decision |
|---|---|
| FR-01.2 – Register the creator as a member | `s2_trip_member`; creator is registered with role `Creator`. |
| FR-02.3 – Register a traveller after invitation acceptance | `s2_trip_member`; accepted traveller is registered with role `Member`. |
| FR-02.4 – Prevent duplicate invitations for existing members | Membership lookup and unique constraint on `(trip_id, user_id)`. |

---

### s2_invitation
**Description:**

Stores invitations sent by a trip creator to travellers who may join a group trip. Each invitation is associated with one trip and one intended recipient. The invitation lifecycle is represented by its status (US-02).

| Column | Type | Constraint | Description |
|---|---|---|---|
| invitation_id | UUID | Primary Key, NOT NULL | Unique identifier of the invitation. |
| trip_id | UUID | Foreign Key, NOT NULL | References the trip in `s2_trip.trip_id`. |
| invited_user_id | TEXT | NULL | External user account identifier of the invited traveller, if the invitation is sent using a user ID. |
| invited_email | TEXT | NULL | Email address of the invited traveller, if the invitation is sent using an email address. |
| status | VARCHAR(16) | NOT NULL, CHECK | Current invitation state: `Pending`, `Accepted`, `Rejected` or `Expired`. |
| sent_at | TIMESTAMPTZ | NOT NULL | Date and time when the invitation was sent. |

**Additional constraints and validation:**

- Each invitation belongs to exactly one trip.
- An invitation must identify its recipient using either `invited_user_id` or `invited_email`.
- Exactly one of these two recipient fields must be populated:

  ```sql
  CHECK (
      (invited_user_id IS NOT NULL AND invited_email IS NULL)
      OR
      (invited_user_id IS NULL AND invited_email IS NOT NULL)
  )
  ```

- The initial status of every newly created invitation must be Pending.
- Only the trip creator may send invitations for that trip.
- An invitation must not be created if the intended traveller is already a member of the trip.
- An invitation must not be created if the intended traveller already has an active (Pending) invitation for the same trip.
- A partial unique index must prevent multiple pending invitations for the same trip and invited_user_id.
- A separate partial unique index must prevent multiple pending invitations for the same trip and normalized email address.
- Email addresses must be normalized (for example, converted to lowercase and trimmed) before duplicate checks.
- The invitation is valid for seven days from sent_at.
- If seven days have passed since the invitation was sent and it is still Pending, its status must become Expired.
- An invitation can only be accepted while its status is Pending and fewer than seven days have passed since sent_at.
- When an invitation is accepted, its status changes to Accepted and the traveller is registered in s2_trip_member with the role Member.
- Updating the invitation status and creating the membership record must be performed in a single transaction.
- If the traveller rejects the invitation, its status changes to Rejected and no membership record is created.
- An invitation with status Rejected or Expired cannot be accepted.
- A new invitation may be sent after an earlier invitation has been rejected or expired, provided that the traveller is not already a member.
- Matching an invitation sent by email to an existing user account is handled by application-level identity resolution.

**Sample data**
| invitation_id | trip_id | invited_user_id | invited_email | status | sent_at |
|---|---|---|---|---|---|
| `c1000000-0000-4000-8000-000000000001` | `a1000000-0000-4000-8000-000000000001` | `user-105` | `NULL` | Pending | `2027-02-01 10:00:00+00` |
| `c1000000-0000-4000-8000-000000000002` | `a1000000-0000-4000-8000-000000000001` | `user-103` | `NULL` | Accepted | `2027-01-20 09:30:00+00` |
| `c1000000-0000-4000-8000-000000000003` | `a1000000-0000-4000-8000-000000000001` | `NULL` | `guest@example.com` | Rejected | `2027-01-25 14:00:00+00` |
| `c1000000-0000-4000-8000-000000000004` | `a1000000-0000-4000-8000-000000000002` | `user-106` | `NULL` | Expired | `2027-01-10 08:00:00+00` |

**Requirement Traceability**
| Requirement ID | Description | Related columns / constraints |
|---|---|---|
| FR-02.1 | Create an invitation for a traveller identified by user ID or email, initially with `Pending` status, and store its sending time. | `invitation_id`, `trip_id`, `invited_user_id`, `invited_email`, `status`, `sent_at`; exactly one of `invited_user_id` or `invited_email` must be provided. |
| FR-02.2 | Send the invitation and provide an invitation link or notification. | `invitation_id`, `invited_user_id`, `invited_email`, `sent_at`; sending the notification or generating the link is handled by application logic. |
| FR-02.3 | Allow a traveller to accept a pending invitation within seven days; mark it as `Accepted` and register the traveller as a trip member. | `status`, `sent_at`; acceptance must also create a corresponding record in `s2_trip_member`. |
| FR-02.4 | Prevent duplicate invitations when the traveller is already a trip member or has an active pending invitation. | `trip_id`, `invited_user_id`, `invited_email`, `status`; application-level membership checks and partial unique indexes prevent duplicate pending invitations. |
| FR-02.5 | Change a pending invitation to `Expired` after seven days. | `status`, `sent_at`; expiration is determined from the seven-day validity period. |

### `s2_trip_place`
**Description:**

Stores the shared list of places selected by members of a trip (US-03). The same external place may appear in multiple trips, but cannot appear twice in the shared list of one trip.

| Column | Type | Constraint | Description |
|---|---|---|---|
| `trip_place_id` | UUID | Primary Key, NOT NULL | Unique identifier of the shared-list entry. |
| `trip_id` | UUID | Foreign Key, NOT NULL | References `s2_trip.trip_id`. |
| `place_id` | TEXT | NOT NULL, CHECK (non-empty) | External place identifier from the place provider; no database foreign key. Its type is provisional pending the agreed contract. |

**Additional constraints and validation:**

- A unique constraint must be defined on (`trip_id`, `place_id`).
- Before creating an entry, S2 obtains valid place information from C1. If this fails, no new place or associated preference is registered.
- A member adding an existing place registers a preference against the existing entry rather than creating a duplicate.
- The initial shared-list entry and its member preference are created in a single transaction.

**Sample data:**

| trip_place_id | trip_id | place_id |
|---|---|---|
| `e2000000-0000-4000-8000-000000000001` | `a1000000-0000-4000-8000-000000000001` | `place-501` |
| `e2000000-0000-4000-8000-000000000002` | `a1000000-0000-4000-8000-000000000001` | `place-502` |
| `e2000000-0000-4000-8000-000000000003` | `a1000000-0000-4000-8000-000000000002` | `place-501` |

### `s2_preference`
**Description:**

Stores a trip member's interest score for a place in the shared list. Each member can register one score per place, from 1 to 5 (US-03). A member without a preference for a place has no row for that place.

| Column | Type | Constraint | Description |
|---|---|---|---|
| `trip_place_id` | UUID | Primary Key (part), Foreign Key, NOT NULL | References `s2_trip_place.trip_place_id`. |
| `trip_member_id` | UUID | Primary Key (part), Foreign Key, NOT NULL | References `s2_trip_member.trip_member_id`. |
| `interest_score` | SMALLINT | NOT NULL, CHECK (interest_score BETWEEN 1 AND 5) | Interest expressed by the member. |

**Additional constraints and validation:**

- The composite primary key is (`trip_place_id`, `trip_member_id`).
- The member and shared place must belong to the same trip.
- A preference update replaces the existing score rather than adding a second row. Updates are permitted only before the trip start date (FR-03.7, DE-F5).
- If an aggregation has already been calculated, registering or updating a preference triggers recalculation of the affected place's scores (FR-05.7).
- A missing preference is not interpreted as a zero score.

**Sample data:**

| trip_place_id | trip_member_id | interest_score |
|---|---|---|
| `e2000000-0000-4000-8000-000000000001` | `b1000000-0000-4000-8000-000000000001` | 4 |
| `e2000000-0000-4000-8000-000000000001` | `b1000000-0000-4000-8000-000000000002` | 2 |
| `e2000000-0000-4000-8000-000000000002` | `b1000000-0000-4000-8000-000000000001` | 5 |

### `s2_poll`
**Description:**

Represents a vote opened by the trip creator to resolve disagreement over shared places, including its deadline, quorum, lifecycle state and final winner (US-04).

| Column | Type | Constraint | Description |
|---|---|---|---|
| `poll_id` | UUID | Primary Key, NOT NULL | Unique identifier of the poll. |
| `trip_id` | UUID | Foreign Key, NOT NULL | References `s2_trip.trip_id`. |
| `deadline` | TIMESTAMPTZ | NOT NULL | Deadline for submitting votes. |
| `quorum` | INTEGER | NOT NULL, CHECK (quorum >= 1) | Minimum number of votes needed for a valid result. |
| `status` | VARCHAR(32) | NOT NULL, CHECK | One of `open`, `closed_valid`, `invalid`, or `awaiting_creator_decision`. |
| `winner_trip_place_id` | UUID | NULL, composite Foreign Key (see below) | The winning option when a final valid result has been decided. |

**Additional constraints and validation:**

- A poll must be opened by the trip creator and contain at least two distinct options in the shared list of that trip.
- When opening or extending a poll, the deadline must be in the future and no later than one day before the trip start date. At creation, the quorum must not exceed the number of trip members.
- A composite foreign key on (`poll_id`, `winner_trip_place_id`) references `s2_poll_option` (`poll_id`, `trip_place_id`). It ensures that the winner belongs to this poll. The winner must be NULL until the result is valid, and NOT NULL in `closed_valid`.
- At the deadline, if fewer votes than the quorum have been received, the poll becomes `invalid` without a winner.
- If the quorum is reached and exactly one option has the highest vote count, the poll becomes `closed_valid` and records that option as the winner.
- If the quorum is reached and multiple options tie for the highest count, the poll becomes `awaiting_creator_decision`. Only the creator may choose one of those tied options, after which the poll becomes `closed_valid`.
- The creator may extend an `invalid` poll with a valid new deadline, returning it to `open` and retaining the existing votes.
- Vote registration, deadline closure and winner selection must be checked and performed transactionally so that concurrent operations cannot produce an inconsistent result. The winner foreign key may be added after both tables are defined.

**Sample data:**

| poll_id | trip_id | deadline | quorum | status | winner_trip_place_id |
|---|---|---|---|---|---|
| `e3000000-0000-4000-8000-000000000001` | `a1000000-0000-4000-8000-000000000001` | `2027-01-02 18:00:00+03:30` | 2 | open | NULL |
| `e3000000-0000-4000-8000-000000000002` | `a1000000-0000-4000-8000-000000000001` | `2026-12-29 17:00:00+03:30` | 1 | closed_valid | `e2000000-0000-4000-8000-000000000002` |

### `s2_poll_option`
**Description:**

Stores the shared places included as options in each place poll (US-04).

| Column | Type | Constraint | Description |
|---|---|---|---|
| `poll_id` | UUID | Primary Key (part), Foreign Key, NOT NULL | References `s2_poll.poll_id`. |
| `trip_place_id` | UUID | Primary Key (part), Foreign Key, NOT NULL | References `s2_trip_place.trip_place_id`. |

**Additional constraints and validation:**

- The composite primary key is (`poll_id`, `trip_place_id`).
- A shared place may occur only once in the same poll.
- The poll and its options must belong to the same trip.
- The service creates a poll and its at least two options in one transaction. Option counts are not stored separately.

**Sample data (selected rows):**

| poll_id | trip_place_id |
|---|---|
| `e3000000-0000-4000-8000-000000000001` | `e2000000-0000-4000-8000-000000000001` |
| `e3000000-0000-4000-8000-000000000001` | `e2000000-0000-4000-8000-000000000002` |
| `e3000000-0000-4000-8000-000000000002` | `e2000000-0000-4000-8000-000000000002` |

The second poll also includes the first shared place; that fourth option row is omitted from this sample.

### `s2_poll_vote`
**Description:**

Stores the option selected by each member in a place poll. A member can vote only once in a particular poll (US-04).

| Column | Type | Constraint | Description |
|---|---|---|---|
| `poll_id` | UUID | Primary Key (part), composite Foreign Key, NOT NULL | Identifies the poll; part of the option foreign key. |
| `trip_member_id` | UUID | Primary Key (part), Foreign Key, NOT NULL | References `s2_trip_member.trip_member_id`. |
| `trip_place_id` | UUID | Composite Foreign Key, NOT NULL | Identifies the selected shared place; part of the option foreign key. |

**Additional constraints and validation:**

- The composite primary key is (`poll_id`, `trip_member_id`), preventing duplicate votes.
- A composite foreign key on (`poll_id`, `trip_place_id`) references `s2_poll_option` (`poll_id`, `trip_place_id`), preventing votes for places outside the poll.
- The voter must be a member of the trip associated with the poll.
- Votes are accepted only while the poll is `open` and the deadline has not passed. A second vote must be rejected, not used to overwrite an existing vote.
- Existing votes are retained when an invalid poll is extended.
- Vote totals are calculated from the stored vote records, including zero-vote options when displaying the result.

**Sample data:**

| poll_id | trip_member_id | trip_place_id |
|---|---|---|
| `e3000000-0000-4000-8000-000000000001` | `b1000000-0000-4000-8000-000000000001` | `e2000000-0000-4000-8000-000000000001` |
| `e3000000-0000-4000-8000-000000000002` | `b1000000-0000-4000-8000-000000000001` | `e2000000-0000-4000-8000-000000000002` |
| `e3000000-0000-4000-8000-000000000002` | `b1000000-0000-4000-8000-000000000002` | `e2000000-0000-4000-8000-000000000002` |

### `s2_aggregation_choice`
**Description:**

Stores the aggregation method selected by the trip creator for itinerary generation (US-05). A trip may have no selection yet, or exactly one current selection. The separate table avoids changing the trip table before team integration.

| Column | Type | Constraint | Description |
|---|---|---|---|
| `trip_id` | UUID | Primary Key, Foreign Key, NOT NULL | References `s2_trip.trip_id`. |
| `method` | VARCHAR(16) | NOT NULL, CHECK | Either `mean` or `min_interest` (least dissatisfaction). |

**Additional constraints and validation:**

- Only the trip creator may select the method; a later selection replaces the previous choice for the trip.
- The group score for a place is computed using the mean or minimum of its registered interest scores, not S5 review ratings.
- Members with no registered preferences for the trip are excluded from the comparison, and their names are returned in the list of members without preferences (FR-05.5, FR-05.6).
- The comparison must provide the average member satisfaction and the least-satisfied member's satisfaction for each method. The precise satisfaction formula and selection of the compared places remain subject to the decision for OQ-F5.
- Derived scores, satisfaction summaries and vote counts are not stored in separate tables. This avoids redundant data and ensures results use the latest preferences. For example, scores of 4 and 2 give a mean score of 3 and a minimum-interest score of 2.

**Sample data:**

| trip_id | method |
|---|---|
| `a1000000-0000-4000-8000-000000000001` | mean |
| `a1000000-0000-4000-8000-000000000002` | min_interest |

#### Cross-table validation and normalization (US-03–US-05)

The sample rows above are illustrative. The two trip identifiers and member identifiers must match the final trip and membership examples; assume the first trip starts on 2027-03-15 and contains both sample members. Samples are a selection rather than a complete database snapshot.

Each table has a primary key; the composite keys preserve the relationship between the relevant entities. Foreign keys are defined only between S2 tables. External identifiers reference service contracts rather than external database tables. Non-key attributes depend on their table's key; the derived data is calculated rather than stored redundantly. Cross-table rules such as same-trip membership, valid option counts, quorum bounds, deadline limits and tied-winner validation are enforced by the service within transactions. Final 3NF and key compatibility will be checked against the combined team-wide design.

### `s2_visit_duration`

**Description:**

Visit duration that members set for a shared place before plan generation (FR-06.19). A later value replaces the earlier one.

| Column | Type | Constraint | Description |
|---|---|---|---|
| trip_place_id | UUID | Primary Key, Foreign Key | References `s2_trip_place` |
| duration_minutes | INTEGER | NOT NULL, CHECK (> 0) | Visit duration |
| set_by | UUID | Foreign Key, NOT NULL | References `s2_trip_member` |
| updated_at | TIMESTAMPTZ | NOT NULL | Last change |

**Sample data:**

| trip_place_id | duration_minutes | set_by | updated_at |
|---|---|---|---|
| `e2000000-0000-4000-8000-000000000001` | 120 | `b1000000-0000-4000-8000-000000000001` | `2027-02-28 18:00:00+03:30` |

### `s2_trip_route`

**Description:**

S6 route selected by the creator for a trip (FR-06.20). Route details are read from S6 and are not copied.

| Column | Type | Constraint | Description |
|---|---|---|---|
| trip_id | UUID | Primary Key (part), Foreign Key | References `s2_trip` |
| route_id | TEXT | Primary Key (part) | Route identifier in S6 |
| added_at | TIMESTAMPTZ | NOT NULL | Selection time |

**Sample data:**

| trip_id | route_id | added_at |
|---|---|---|
| `a1000000-0000-4000-8000-000000000001` | `route-57` | `2027-02-28 19:00:00+03:30` |

### `s2_itinerary_version`

**Description:**

One version of a trip itinerary (US-06, US-07).

| Column | Type | Constraint | Description |
|---|---|---|---|
| itinerary_version_id | UUID | Primary Key | Version identifier |
| trip_id | UUID | Foreign Key, NOT NULL | References `s2_trip` |
| version_no | INTEGER | UNIQUE with trip_id; NULL only when rejected | Version number |
| status | VARCHAR(16) | NOT NULL, CHECK (active, replaced, rejected) | At most one `active` per trip (partial unique index) |
| created_by | UUID | Foreign Key, NOT NULL | References `s2_trip_member` |
| created_at | TIMESTAMPTZ | NOT NULL | Creation time |

**Sample data:**

| itinerary_version_id | trip_id | version_no | status | created_by | created_at |
|---|---|---|---|---|---|
| `f1000000-0000-4000-8000-000000000001` | `a1000000-0000-4000-8000-000000000001` | 1 | replaced | `b1000000-0000-4000-8000-000000000001` | `2027-03-01 10:00:00+03:30` |
| `f1000000-0000-4000-8000-000000000002` | `a1000000-0000-4000-8000-000000000001` | 2 | active | `b1000000-0000-4000-8000-000000000002` | `2027-03-02 11:00:00+03:30` |


### `s2_itinerary_stop`

**Description:**

Stable identity of a stop across all versions. Attendance refers to this table.

| Column | Type | Constraint | Description |
|---|---|---|---|
| itinerary_stop_id | UUID | Primary Key | Stop identifier |
| trip_id | UUID | Foreign Key, NOT NULL | References `s2_trip` |
| place_id | TEXT | NULL | Place identifier in C1 |
| event_session_id | TEXT | NULL | Event session identifier in S3 |
| route_id | TEXT | NULL | Route identifier in S6 |
| closed_at | TIMESTAMPTZ | NULL | When the stop was marked closed (FR-08.1) |

CHECK: at least one of `place_id`, `event_session_id`, `route_id` is set, and `place_id` and `event_session_id` are not both set.

**Sample data:**

| itinerary_stop_id | trip_id | place_id | event_session_id | route_id | closed_at |
|---|---|---|---|---|---|
| `c1000000-0000-4000-8000-000000000001` | `a1000000-0000-4000-8000-000000000001` | `place-501` | NULL | NULL | NULL |
| `c1000000-0000-4000-8000-000000000002` | `a1000000-0000-4000-8000-000000000001` | NULL | NULL | `route-57` | NULL |
| `c1000000-0000-4000-8000-000000000003` | `a1000000-0000-4000-8000-000000000001` | `place-502` | NULL | NULL | NULL |
| `c1000000-0000-4000-8000-000000000004` | `a1000000-0000-4000-8000-000000000001` | `place-503` | NULL | NULL | `2027-03-14 08:00:00+03:30` |


### `s2_version_stop`

**Description:**

Schedule of a stop in a specific version.

| Column | Type | Constraint | Description |
|---|---|---|---|
| itinerary_version_id | UUID | Primary Key (part), Foreign Key | Version |
| itinerary_stop_id | UUID | Primary Key (part), Foreign Key | Stop |
| starts_at | TIMESTAMPTZ | NOT NULL | Visit start; gives the day and order |
| duration_minutes | INTEGER | NOT NULL, CHECK (> 0) | Visit duration |
| is_data_limited | BOOLEAN | NOT NULL, DEFAULT false | Built without S3 or S7 data (FR-06.11) |

**Sample data:**

| itinerary_version_id | itinerary_stop_id | starts_at | duration_minutes | is_data_limited |
|---|---|---|---|---|
| `f1000000-0000-4000-8000-000000000002` | `c1000000-0000-4000-8000-000000000001` | `2027-03-15 09:00:00+03:30` | 120 | false |
| `f1000000-0000-4000-8000-000000000002` | `c1000000-0000-4000-8000-000000000002` | `2027-03-16 09:00:00+03:30` | 90 | false |
| `f1000000-0000-4000-8000-000000000002` | `c1000000-0000-4000-8000-000000000004` | `2027-03-16 11:00:00+03:30` | 90 | false |


### `s2_replacement_proposal`

**Description:**

Replacement proposed after a stop closes (US-08).

| Column | Type | Constraint | Description |
|---|---|---|---|
| proposal_id | UUID | Primary Key | Proposal identifier |
| base_version_id | UUID | Foreign Key, NOT NULL | Version the proposal is based on |
| closed_stop_id | UUID | Foreign Key, NOT NULL | References `s2_itinerary_stop` |
| status | VARCHAR(24) | NOT NULL, CHECK (awaiting_approval, approved, rejected, not_built) | State |
| vote_deadline | TIMESTAMPTZ | NULL only for not_built | Set by the creator |
| created_at | TIMESTAMPTZ | NOT NULL | Creation time |

**Sample data:**

| proposal_id | base_version_id | closed_stop_id | status | vote_deadline | created_at |
|---|---|---|---|---|---|
| `f2000000-0000-4000-8000-000000000001` | `f1000000-0000-4000-8000-000000000002` | `c1000000-0000-4000-8000-000000000004` | awaiting_approval | `2027-03-14 20:00:00+03:30` | `2027-03-14 09:00:00+03:30` |
| `f2000000-0000-4000-8000-000000000002` | `f1000000-0000-4000-8000-000000000002` | `c1000000-0000-4000-8000-000000000004` | not_built | NULL | `2027-03-14 08:30:00+03:30` |


### `s2_replacement_stop`

**Description:**

Proposed stops for the rest of that day. On approval a new version is built from them.

| Column | Type | Constraint | Description |
|---|---|---|---|
| proposal_id | UUID | Primary Key (part), Foreign Key | Proposal |
| itinerary_stop_id | UUID | Primary Key (part), Foreign Key | Stop |
| starts_at | TIMESTAMPTZ | NOT NULL | Proposed start |
| duration_minutes | INTEGER | NOT NULL, CHECK (> 0) | Proposed duration |

**Sample data:**

| proposal_id | itinerary_stop_id | starts_at | duration_minutes |
|---|---|---|---|
| `f2000000-0000-4000-8000-000000000001` | `c1000000-0000-4000-8000-000000000002` | `2027-03-16 09:00:00+03:30` | 90 |
| `f2000000-0000-4000-8000-000000000001` | `c1000000-0000-4000-8000-000000000003` | `2027-03-16 11:00:00+03:30` | 90 |


### `s2_replacement_vote`

**Description:**

A member approval or rejection of a proposal. A changed vote updates the same row (`is_approved`, `voted_at`).

| Column | Type | Constraint | Description |
|---|---|---|---|
| proposal_id | UUID | Primary Key (part), Foreign Key | Proposal |
| trip_member_id | UUID | Primary Key (part), Foreign Key | Voter |
| is_approved | BOOLEAN | NOT NULL | Approve or reject |
| voted_at | TIMESTAMPTZ | NOT NULL | Voting time |

**Sample data:**

| proposal_id | trip_member_id | is_approved | voted_at |
|---|---|---|---|
| `f2000000-0000-4000-8000-000000000001` | `b1000000-0000-4000-8000-000000000001` | true | `2027-03-14 10:00:00+03:30` |
| `f2000000-0000-4000-8000-000000000001` | `b1000000-0000-4000-8000-000000000002` | false | `2027-03-14 11:00:00+03:30` |


#### Cross-table validation (US-06–US-08)

These rules are enforced by the service within transactions:

- A version and all its stops belong to the same trip.
- A proposal's base version and closed stop belong to the same trip, and the base version contains that stop.
- Only members of that trip may vote, while the proposal is `awaiting_approval` and before `vote_deadline`.
- Approving a proposal and creating the new active version happen in one transaction.
- Before a proposal is applied, `base_version_id` must still be the active version; otherwise it is not applied.
- A partial unique index on `closed_stop_id` allows only one `awaiting_approval` proposal per stop.
- The member in `set_by` belongs to the same trip as the shared place.

### `s2_attendance`
**Description:**

Stores the attendance reported by a trip member for an itinerary stop. Each member can have only one attendance record for each stop.

The attendance timestamp is generated by the server when the attendance is registered.

| Column | Type | Constraint | Description |
|---|---|---|---|
| `attendance_id` | UUID | Primary Key, NOT NULL | Unique identifier of the attendance record. |
| `trip_member_id` | UUID | Foreign Key, NOT NULL | References the member who reported attendance in `s2_trip_member`. |
| `itinerary_stop_id` | UUID | Foreign Key, NOT NULL | References the itinerary stop where attendance was reported in `s2_itinerary_stop`. |
| `attended_at` | TIMESTAMPTZ | NOT NULL | Date and time when the attendance was registered. |

**Additional constraints and validation:**

- A unique constraint must be defined on (`trip_member_id`, `itinerary_stop_id`) to prevent duplicate attendance records.
- The member must belong to the trip.
- The stop must belong to the active itinerary of that trip.
- Attendance cannot be registered if the trip has already finished.
- The attendance timestamp is assigned by the server.

**Sample data:**

| attendance_id | trip_member_id | itinerary_stop_id | attended_at |
|---|---|---|---|
| `a1000000-0000-4000-8000-000000000001` | `b1000000-0000-4000-8000-000000000001` | `c1000000-0000-4000-8000-000000000001` | `2027-03-15 09:15:00+03:30` |
| `a1000000-0000-4000-8000-000000000002` | `b1000000-0000-4000-8000-000000000002` | `c1000000-0000-4000-8000-000000000001` | `2027-03-15 09:20:00+03:30` |

### `s2_review_permission`
**Description:**

Stores the one-time review permission created after a member's attendance is registered. S2 is the authority for issuing, expiring and consuming the permission. S5 owns review content and ratings; S2 does not store them.

| Column | Type | Constraint | Description |
|---|---|---|---|
| `review_permission_id` | UUID | Primary Key, NOT NULL | Unique permission identifier; also used as JWT `jti`. |
| `attendance_id` | UUID | Foreign Key, UNIQUE, NOT NULL | References the attendance record that created this permission. At most one permission is issued per attendance under the current policy. |
| `status` | VARCHAR(20) | NOT NULL, CHECK | `pending_delivery`, `available`, `consumed` or `expired`. |
| `created_at` | TIMESTAMPTZ | NOT NULL | Permission creation and JWT issue time (`iat`). |
| `delivered_at` | TIMESTAMPTZ | NULL | Time S5 acknowledged receipt of the signed permission. |
| `consumed_at` | TIMESTAMPTZ | NULL | Time S2 atomically consumed the permission after an authenticated S5 request. |
| `consume_request_id` | UUID | NULL, UNIQUE | Idempotency identifier supplied by S5 for the consume operation; allows a safe retry if the successful response was lost. |
| `delivery_attempts` | INTEGER | NOT NULL, DEFAULT 0, CHECK | Number of delivery attempts; must be zero or greater. |
| `next_retry_at` | TIMESTAMPTZ | NULL | Scheduled time for the next delivery retry. |
| `expires_at` | TIMESTAMPTZ | NOT NULL | Absolute expiry time (`exp`); permission is invalid when `now() >= expires_at`. |
| `signing_key_id` | VARCHAR(64) | Foreign Key, NOT NULL | Identifies the S2 public key in `s2_review_signing_key` that corresponds to the private key used to sign the JWT. |

**Constraints and validation:**

- A unique constraint on `attendance_id` ensures at most one permission per attendance under the current policy.
- `expires_at` must be later than `created_at`.
- `status` accepts only `pending_delivery`, `available`, `consumed` and `expired`.
- `consumed_at` and `consume_request_id` are non-NULL only when `status = 'consumed'`; `delivered_at` is set after S5 acknowledges delivery.
- A retry with the same `consume_request_id` and the same permission returns the original successful result without consuming again. A different request ID for an already-consumed permission is rejected.
- S2 must not mark a permission `available` until S5 acknowledges successful delivery.
- Delivery retries do not extend `expires_at`.
- A permission is consumable only when its status is `available` and the current time is earlier than `expires_at`.
- Consumption must match the `sub` (user), `stop_id` and `place_id` claims in the signed token against the attendance and itinerary records stored by S2.
- The consume operation must use a database transaction and a conditional update (or `SELECT ... FOR UPDATE`) so exactly one concurrent request can change `available` to `consumed`.
- A consumed or expired permission can never be consumed again.
- The raw JWT and private signing key are not stored in this table. The JWT is delivered to S5; S2 stores its authoritative claims through the attendance relationship and permission row.
- Review text, media and rating are not stored in this table.

**Sample data:**

| review_permission_id | attendance_id | status | created_at | delivered_at | consumed_at | consume_request_id | delivery_attempts | next_retry_at | expires_at | signing_key_id |
|---|---|---|---|---|---|---|---:|---|---|---|
| `d1000000-0000-4000-8000-000000000001` | `a1000000-0000-4000-8000-000000000001` | `available` | `2027-03-15 09:15:01+03:30` | `2027-03-15 09:15:02+03:30` | NULL | NULL | 1 | NULL | `2027-03-22 09:15:01+03:30` | `s2-review-2027-01` |
| `d1000000-0000-4000-8000-000000000002` | `a1000000-0000-4000-8000-000000000002` | `pending_delivery` | `2027-03-15 09:20:01+03:30` | NULL | NULL | NULL | 2 | `2027-03-15 09:25:00+03:30` | `2027-03-22 09:20:01+03:30` | `s2-review-2027-01` |

### `s2_review_signing_key`
**Description:**

Stores public-key metadata used by S5 to verify review-permission JWT signatures. The private key is not stored in PostgreSQL; it must be held in a secret manager, KMS or protected deployment secret accessible only to the S2 signing component.

| Column | Type | Constraint | Description |
|---|---|---|---|
| `signing_key_id` | VARCHAR(64) | Primary Key, NOT NULL | Key identifier (`kid`) included in the JWT protected header. |
| `algorithm` | VARCHAR(16) | NOT NULL, CHECK | Signing algorithm; initially `RS256` only. |
| `public_jwk` | JSONB | NOT NULL | Public JSON Web Key published to S5 through the JWKS endpoint. Must contain public RSA parameters only (`kty`, `kid`, `use`, `alg`, `n`, `e`); it must never contain private parameters such as `d`, `p`, `q`, `dp`, `dq` or `qi`. |
| `status` | VARCHAR(16) | NOT NULL, CHECK | `active`, `retired` or `revoked`. |
| `created_at` | TIMESTAMPTZ | NOT NULL | Time the key was registered. |
| `retired_at` | TIMESTAMPTZ | NULL | Time the key stopped signing new permissions. |
| `revoked_at` | TIMESTAMPTZ | NULL | Time the key was revoked due to compromise or another security incident. |

**Constraints and key-rotation rules:**

- Only one non-revoked key should be active for issuing new permissions at a time (enforce with a partial unique index or application-level transaction).
- New permissions are signed only with the active key.
- Retired keys remain in the JWKS response until all permissions signed with them have expired (plus the agreed clock-skew allowance).
- Revoked keys are removed from the trusted JWKS response immediately. Permissions signed with a revoked key are rejected, even if their `expires_at` has not passed.
- S5 caches JWKS for a short, agreed period and refreshes it when it encounters an unknown `kid`; S2 must publish key-rotation changes before using the new key.
- The public key is not secret, but its integrity and source must be protected by authenticated service-to-service communication (HTTPS/TLS and service authentication).

### Suggested PostgreSQL constraints and indexes

```sql
ALTER TABLE s2_review_permission
    ADD CONSTRAINT ck_review_permission_expiry
    CHECK (expires_at > created_at);

ALTER TABLE s2_review_permission
    ADD CONSTRAINT ck_review_permission_consumed_fields
    CHECK ((status = 'consumed') = (consumed_at IS NOT NULL AND consume_request_id IS NOT NULL));

CREATE UNIQUE INDEX ux_review_permission_consume_request
    ON s2_review_permission (consume_request_id)
    WHERE consume_request_id IS NOT NULL;

CREATE INDEX ix_review_permission_retry
    ON s2_review_permission (next_retry_at)
    WHERE status = 'pending_delivery';

CREATE INDEX ix_review_permission_expiry
    ON s2_review_permission (expires_at)
    WHERE status IN ('pending_delivery', 'available');

CREATE UNIQUE INDEX ux_one_active_review_signing_key
    ON s2_review_signing_key ((status))
    WHERE status = 'active';
```

The `status` check constraint must be updated to include `expired`. The SQL above is illustrative migration guidance and must be adapted to the exact constraints and naming conventions in the team's final schema.

### JWT format and validation

S2 signs each permission as a compact JWS using RS256. The protected header is similar to:

```json
{
  "typ": "JWT",
  "alg": "RS256",
  "kid": "s2-review-2027-01"
}
```

The payload is similar to:

```json
{
  "iss": "S2",
  "aud": "S5",
  "sub": "<user_id>",
  "jti": "d1000000-0000-4000-8000-000000000001",
  "stop_id": "c1000000-0000-4000-8000-000000000001",
  "place_id": "C1-place-1043",
  "iat": 1805098501,
  "nbf": 1805098501,
  "exp": 1805703301
}
```

`sub` is the external user identifier from the member record; `jti` is `review_permission_id`; `stop_id` is the S2 itinerary-stop identifier; and `place_id` is the canonical C1 place identifier. The example timestamps are illustrative only. The actual `exp` value must equal the stored `expires_at`.

S5 validation sequence:

1. Read `kid` and `alg` from the protected JWT header; reject algorithms other than the agreed `RS256` (never accept `none` or an algorithm selected from untrusted input).
2. Obtain the matching public JWK from S2's authenticated JWKS endpoint and verify the JWS signature.
3. Validate exact `iss = S2`, `aud = S5`, `nbf`, `iat` and `exp`, allowing only a small agreed clock-skew tolerance.
4. Compare the user, stop and place in the verified claims with the review being submitted.
5. Call S2's consume endpoint. S2 independently checks the stored permission, expiry, attendance relation and identifiers, and atomically consumes it. S5 must not treat signature validation alone as proof that the permission is unused.
6. Create the review only if S2 returns a successful consumption response. S5 should make its review-creation flow idempotent so a retry after a network timeout does not create duplicate reviews.

### S2–S5 API operations supported by this data model

| Operation | Direction | Suggested endpoint | Data used |
|---|---|---|---|
| Deliver signed review permission | S2 → S5 | S5-provided delivery endpoint (to be agreed) | `s2_attendance`, `s2_review_permission`, `s2_review_signing_key` |
| Publish public signing keys | S5 → S2 | `GET /api/v1/review-permissions/jwks` | `s2_review_signing_key` (public JWKs only) |
| Verify and consume permission | S5 → S2 | `POST /api/v1/review-permissions/consume` | `s2_attendance`, `s2_review_permission`, `s2_review_signing_key` |

**Suggested consume request (after S5 has verified the JWT signature):**

S5 sends an `Idempotency-Key` header containing a UUID as `consume_request_id`.

```http
POST /api/v1/review-permissions/consume
Idempotency-Key: 7e0a0000-0000-4000-8000-000000000001
```

```json
{
  "permission_id": "d1000000-0000-4000-8000-000000000001",
  "user_id": "<user_id>",
  "stop_id": "c1000000-0000-4000-8000-000000000001",
  "place_id": "C1-place-1043"
}
```

**Successful consume response:**

```json
{
  "permission_id": "d1000000-0000-4000-8000-000000000001",
  "status": "consumed",
  "consumed_at": "2027-03-15T09:16:00+03:30"
}
```

S2 authenticates S5 as a service before processing this endpoint. A retry with the same idempotency key returns the original successful result; a different key for an already-consumed permission returns `409 already_consumed`. An expired permission returns `410 expired`; mismatched claims return `403 permission_mismatch`; and an unknown permission returns `404 not_found`. The endpoint must be protected by TLS and service-to-service authentication. The precise auth mechanism, response envelope and error format are finalized in `contracts/s2/openapi.yaml` with S5.

## 4. Contract and Data

### Shared places, preferences and voting

The following is a preliminary source mapping for the S2 operations in this scope. It identifies sources of logical response fields, not agreed API names or schemas. Exact field names and types must be aligned with `openapi.yaml` before the contract is agreed.

| Contract operation / information | Data source | Description |
|---|---|---|
| Regional recommendations | S1 contract | Suggested external place identifiers are returned by S1. |
| Validate place and retrieve place details | C1 contract | Retrieves authoritative place information; S2 stores the agreed external place identifier. |
| Shared list and member preferences | `s2_trip_place`, `s2_preference`, `s2_trip_member` and agreed external contracts | Shared-list entry, trip identifier, place identifier, member identifier and interest score come from S2; place and member display information is obtained through the appropriate contract or team-defined member source. |
| Register or update member preference | `s2_trip_place`, `s2_preference` | Returns the shared place and current saved interest score. |
| Create or view a poll | `s2_poll`, `s2_poll_option` | Poll identifier, trip identifier, deadline, quorum, status and available shared-place options. |
| Register a vote | `s2_poll_vote` | Poll identifier, voter and selected option. |
| Poll result | `s2_poll`, `s2_poll_option`, `s2_poll_vote` | Result status, winner and calculated vote counts for each option. |
| Extend a poll or resolve a tie | `s2_poll`, `s2_poll_vote` | Updated deadline or confirmed winning option and status; existing votes are preserved. |
| Aggregated scores and satisfaction comparison | `s2_preference`, `s2_trip_place`, `s2_trip_member` | Group scores and satisfaction are calculated from registered preferences; the membership set is used to find members without preferences. |
| Select the aggregation method | `s2_aggregation_choice` | Stores and returns the selected method for the trip. |

### Itinerary and rescheduling

| Contract operation / information | Data source | Description |
|---|---|---|
| Visit duration and route selection | `s2_visit_duration`, `s2_trip_route` | Inputs saved before plan generation. |
| Show the active itinerary | `s2_itinerary_version`, `s2_itinerary_stop`, `s2_version_stop` | Version number, stops, times and durations; place names come from C1. |
| Edit the itinerary | same tables | The base version is compared with the active one; an accepted change creates a new version. |
| Replacement proposal and votes | `s2_replacement_proposal`, `s2_replacement_stop`, `s2_replacement_vote` | Proposal state, proposed stops and votes. |
| Planned trip information for S4 | `s2_trip`, active version and its stops | Places and times (FR-08.11). |

### Attendance and review permission

This section maps the data used by the S2–S5 contract to its source tables. The exact field names must be finalized after the contract is agreed upon with S5.

| Contract operation / information | Data source | Description |
|---|---|---|
| Attendance registration | `s2_attendance` | The member identifier, itinerary stop identifier, and attendance timestamp are stored in this table. |
| Review permission delivery to S5 | `s2_attendance`, `s2_review_permission`, `s2_review_signing_key` | S2 signs a JWT using the active private key, includes `kid`, and sends the token, expiry and key identifier to S5. |
| Public-key publication | `s2_review_signing_key` | S2 publishes public JWKs through JWKS; private key material is held outside the database. |
| Permission delivery retry | `s2_review_permission` | The permission status, delivery attempt count, next retry time and fixed expiry are stored here. |
| Permission verification by S5 | `s2_review_signing_key`, signed JWT | S5 verifies the signature and standard claims using the public key and then asks S2 to consume the permission. |
| Permission consumption | `s2_attendance`, `s2_review_permission` | S2 checks the stored permission and matching user/stop/place identifiers and atomically changes `available` to `consumed`. |
| Review content and rating | S5 database | Review text and rating are stored and managed by S5, not by S2. |

## Requirement Traceability

Trip, member and invitation traceability is listed under each table in section 3.

| Requirement | Related table / design decision |
|---|---|
| FR-03.1–FR-03.3 – Place discovery | External service contracts; regional recommendations are fetched on demand. The final discovery scope follows the agreed SRS. |
| FR-03.4 – Register a place with interest | `s2_trip_place` and `s2_preference`; atomic registration following place validation. |
| FR-03.5–FR-03.6 – Display the shared list and prevent duplicate places | Unique (`trip_id`, `place_id`); join with `s2_preference` and resolve display information. |
| FR-03.7, FR-03.9 – Update interest and enforce its range | `s2_preference.interest_score`, composite primary key, range check and trip start-date validation. |
| FR-03.8 – Reject registration when required place information is unavailable | C1 validation before registration; no partial records. |
| FR-04.1–FR-04.3 – Create, validate and display a poll | `s2_poll`, `s2_poll_option`; creator authorization, deadline, quorum and same-trip options. |
| FR-04.4–FR-04.5, FR-04.10 – Accept one vote per member only while open | `s2_poll_vote`; composite primary key, eligible option and membership checks, and poll state/deadline validation. |
| FR-04.6–FR-04.8 – Close a poll and report the valid or invalid result | `s2_poll.status`, winner option and vote counts derived from `s2_poll_vote`. |
| FR-04.9 – Extend an invalid poll | Update `s2_poll.deadline` and state; preserve votes. |
| FR-04.11–FR-04.12 – Resolve a tie | `awaiting_creator_decision` state; creator selects a tied top option; store winner and `closed_valid` atomically. |
| FR-05.1–FR-05.3 – Aggregate and compare satisfaction | Mean and minimum scores derived from `s2_preference`; exact satisfaction calculation follows OQ-F5. |
| FR-05.4 – Select aggregation method | `s2_aggregation_choice`. |
| FR-05.5–FR-05.6 – Exclude and display members without preferences | Compare trip members against registered preferences. |
| FR-05.7 – Recalculate after a preference changes | Recompute affected place scores from current `s2_preference` records. |

| Requirement | Related table / design decision |
|---|---|
| FR-06.1–FR-06.18 | `s2_itinerary_version`, `s2_itinerary_stop`, `s2_version_stop` |
| FR-06.19 | `s2_visit_duration` |
| FR-06.20 | `s2_trip_route` |
| FR-07.1–FR-07.8 | Versions; base version compared with the active version |
| FR-08.1–FR-08.12 | `closed_at` and the three replacement tables |

| Requirement | Related table / design decision |
|---|---|
| FR-09.1 – Register attendance | `s2_attendance`; stores the member, stop, and registration time. |
| FR-09.2 – Reject attendance for a stop outside the itinerary | Application-level validation against the active itinerary. |
| FR-09.3 – Prevent duplicate attendance | Unique constraint on (`trip_member_id`, `itinerary_stop_id`). |
| FR-09.4 – Issue one-time review permission | `s2_review_permission`; one signed permission per attendance record, with `expires_at`, `signing_key_id` and JWT `jti`. |
| FR-09.5 – Retry delivery if S5 is unavailable | `status`, `delivery_attempts`, `next_retry_at` and fixed `expires_at` in `s2_review_permission`. |
| FR-09.9 – Verify and consume permission | S5 verifies the RS256 signature using S2 JWKS; S2 atomically checks and consumes the stored permission. |
| FR-09.10 – Reject invalid or consumed permission | Reject invalid signature, unknown/revoked key, mismatched claims, expired, missing or already consumed permission. |

## Open Integration Points

### Shared places and voting

1. Confirm the final names and types of `s2_trip.trip_id` and `s2_trip_member.trip_member_id`, including how a membership is associated with its trip, with the trip and membership design.
2. Confirm the canonical external `place_id` type and identity shared by S1 and C1; align the shared-list entry and itinerary references. The TEXT representation is provisional.
3. Confirm the satisfaction-comparison definition under OQ-F5 and align the aggregation method codes with the itinerary-generation contract. Keep US-04 place polls separate from US-08 replacement approval.
4. Finalize the US-03–US-05 response-field source mapping after the operations and schemas are agreed. Keep the S4 closure-alert handling in the itinerary and integration design rather than duplicating it in the shared-place tables.

### Itinerary and rescheduling

1. Confirm whether a route stop takes its duration from S6 or from the creator (OQ-F13).
2. Decide whether the reason for a rejected itinerary version must be stored.
3. Decide whether the group sets daily start and end times.
4. Confirm whether routes are only selected by the creator or are also scored by members like places.

### Attendance and review permission

1. Confirm the exact names and primary-key types of `s2_trip_member` and `s2_itinerary_stop` with the team members responsible for trip members and itinerary design.
2. Agree with S5 on the JWT claim names, JWKS endpoint, consume request/response, service authentication and delivery endpoint.
3. Agree on the permission validity duration and clock-skew allowance; these are configuration/contract decisions and are not fixed by this data model.
4. Agree on delivery retry policy and what happens if a permission expires before S5 acknowledges delivery.
5. Decide the private-key storage mechanism (KMS/secret manager) and key-rotation/revocation procedure; never store private keys in PostgreSQL.
6. Update `contracts/s2/openapi.yaml` after the S2–S5 contract is agreed, then merge this ER fragment into the complete S2 ER diagram and check the final design for consistency and 3NF.
