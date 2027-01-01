---
team: S5A      # filled in by the course staff
doc: srs
version: "1.1"      # 1.0 is the Phase 3 document; every later change raises it (section 11)
---

# Software Requirements Specification — S5A Reviews, Media & Trust

## 1. Introduction

### 1.1 Purpose

This document specifies `S5A` (Reviews, Media & Trust), the shared layer for user-generated content: reviews and ratings, media, and trust (fraud detection and moderation). It is used by team Prometheus, by the services that depend on `S5A`, and by the team coach.

### 1.2 Service boundary

| Part | Items |
| --- | --- |
| We own | Reviews (rating 1–5, text, previous versions, status); consumed review licenses (`jti`); target scores (Bayesian average and count); media files, processed versions and processing status; private media metadata (EXIF time and location, pHash); fraud rules, flags, user reports and the moderation queue; moderation and appeal decisions; computed organizer reputation |
| We do not own (with the owning service) | Places (C1); trails and hike verification (S4); programs, events, organizers and participation verification (S3); trips and stop attendance (S2); issuing review licenses (S2, S3, S4); heritage records and applying damage reports to them (S7); stories, virtual tours and panorama tiling (S8); search index and map layers (S1); links from media to other services' content (the content owner); user identity and roles, including moderator (core authentication service) |
| We provide to others | Score and count of public reviews for one or up to 100 targets (S1, S2); public reviews of a target (S1, S2, S3, S4; pending coordination); media upload, processing and storage with a result event (S4, S7, S8); content-removed events (S1, S2, S4, S7, S8); organizer reputation (S3, conditional on OQ-04); heritage damage reports (S7, proposed, conditional on OQ-02); confirmed place attributes (C1, S1; optional, conditional on OQ-01) |
| Pending ownership | Damage reports (OQ-02): S5A is proposed to receive, validate and hand them to S7. Place attributes (OQ-01): S5A is proposed to collect answers and compute agreement |

### 1.3 Out of scope

- Issuing review licenses and verifying user attendance: this is the job of `S2`, `S3` and `S4`.
- Machine-learning fraud detection: only rule-based detection this term.
- Video upload and playback.
- Panorama tiling: this is the job of `S8`; `S5A` only stores the file and a small version, and any further processing depends on `OQ-05`.
- Business-owner replies to reviews and "helpful" votes.
- Automatic translation of reviews.
- Email or SMS notifications to users, including telling a reporter the outcome of a report.

### 1.4 Glossary

| Term | Definition | Defined by |
| --- | --- | --- |
| Review | An integer rating from 1 to 5 and a text of up to 2000 characters, submitted by a user holding a valid license about a target | S5A |
| Review target | The place, trail or program a review is about, identified by a target type and the ID given by the owning service | S5A (each type: owning service) |
| Place | Anything that has a place ID in Facilities & Transportation | C1 |
| Trail | A nature trail with an ID assigned by S4 | S4 |
| Program | An event or experience with a specific organizer | S3 |
| Organizer | A user whose organizer role is verified in S3 | S3 |
| Heritage site | A historical or heritage work with a record in S7 | S7 |
| Verified attendance | A user's presence at a target, confirmed by the license issuer from its own data (trail completion, registration, trip stop) | S2, S3, S4 |
| Review license | A signed, single-use token holding issuer, user ID, target type and ID, expiry time and a unique ID (`jti`), issued after verified attendance | Issuer: S2, S3 or S4; shared format pending `OQ-03` |
| Target score | Bayesian average of the ratings of a target's published and reported reviews, together with their count | S5A |
| Organizer reputation | One Bayesian average over the pooled public reviews of all programs of an organizer, with their count (conditional on `OQ-04`; formula in `DE-01`) | S5A |
| Media | An image, panorama or audio file uploaded through S5A, with its processed versions | S5A |
| Media owner service | The service (S4, S7 or S8) that uploads media on behalf of a user and keeps the link to its own content | S4, S7, S8 |
| Fraud rule | A condition on a review, media or author behavior that marks the item as suspicious when true | S5A |
| Suspicious review | A review for which at least one fraud rule fired | S5A |
| Hiding | Removing a review or media by moderator decision; the content is not shown and does not count in scores | S5A |
| Moderator | A user with the moderator role in the authentication service | S5A (role: authentication service) |
| Damage report | A user's report of damage to a heritage site, with a description and at least one image | Ownership open (`OQ-02`) |
| Place attribute | A yes/no feature from a fixed list (such as wheelchair-accessible entrance) that users answer about a place | Open question (`OQ-01`) |
| Public review | A review in the published or reported state; visible and counted until a moderator decides | S5A |

### 1.5 References

- Phase 2 service description of `S5` Reviews, Media & Trust.
- Phase 3 requirements document of team Prometheus (version 1.1).
- Coach meeting notes of Phase 3 (19 and 23 Azar 1405).
- Service catalog: `catalog/services.yaml`.

## 2. Overall description

### 2.1 Background and need

The system helps travelers find attractions, nature trails, programs and historical sites in Iran and plan their trips. Most of these decisions depend on the experience of people who have been there before. If those experiences are fake, promotional or outdated, the suggestions of the atlas, the trip planner and the events service become misleading too.

`S5A` is the shared user-generated-content layer and has three main jobs:

1. **Reviews and ratings:** only someone whose attendance another service has confirmed, holding a single-use review license, can review; target scores are computed from these reviews.
2. **Media:** upload, processing and storage of photos, panoramas and audio for all services, with personal metadata removed from public versions.
3. **Trust:** detecting suspicious reviews with fraud rules, a human moderation queue, and publishing hide events so that removed content is not shown by any service.

It creates value for travelers (decisions based on real experience), for `S1` and `S2` (ranking places with trustworthy scores), for `S3` (organizer reputation) and for `S4`, `S7` and `S8` (media processing without building their own infrastructure).

### 2.2 Problem domain

| Role | Description |
| --- | --- |
| Traveler (author) | A user whose attendance at a place, trail or program is confirmed and who submits a review, photo, damage report or attribute answer |
| Reader | Any user, even without login, who views the reviews and score of a target |
| Moderator | A user with the moderator role who reviews suspicious and reported items and decides on them |
| License issuers (S2, S3, S4) | Issue signed review licenses after confirming a user's attendance |
| Data and event consumers | S1 and S2: scores; S3: reputation; S7: damage reports; S1, S2, S4, S7, S8: hide events; S1, S2, S3, S4: public reviews (proposed list) |
| Media owner services (S4, S7, S8) | Upload media through S5A on behalf of the user and keep the link to their own content |

**Main data:** review, consumed license, target score, media and its versions, private media metadata, user report, rule flag, moderation decision, damage report, place attribute answer and the event outbox. Permanent ownership of damage reports and place attributes depends on `OQ-02` and `OQ-01`.

**Main processes:**

- Review submission: verify license → check content → run fraud rules → publish or queue for moderation → update score.
- Media upload: issue signed URL → user uploads directly to object storage → confirm → background processing → result event.
- Moderation: queue of suspicious and reported items → approve, hide or dismiss reports → hide event → appeal handling.

**Limits:**

- Services share no database; data of other services is read only through their API or events (`NFR-11`).
- Files go directly from the user to object storage and do not pass through the service API (`NFR-10`).
- The system runs on one server with Docker Compose; performance figures assume 50 concurrent users (`DE-03`).

### 2.3 Operational scenario

1. A week earlier Sara planned a two-day trip to Tehran and Alborz in `S2`. On Thursday she starts the "Darband to Shirpala" trail with the `S4` app and completes it. `S4` confirms the hike and gives Sara a signed review license for this trail.
2. At the end of the day Sara selects three photos of the trail conditions. `S5A` gives a temporary upload URL for each; the photos go directly to storage, and a background queue creates small and medium versions and removes the GPS location from the public versions (`US-02`).
3. Sara gives a rating of 4 and writes about ice on the last part of the trail, sending the license with it. `S5A` checks the license signature with the public key of `S4`, makes sure it was not used before and runs the fraud rules. No rule fires, so it publishes the review and updates the trail score (`US-01`).
4. On Friday morning Ali plans next weekend for his friends in `S2`. `S2` gets the scores of 35 suggested places and trails from `S5A` in one request and ranks them (`US-08`). Ali sees Sara's review and photos on the Darband trail page (`US-05`).
5. The same day ten five-star reviews arrive within an hour for a cafe on the trail. The "review burst" rule fires and new reviews go to the moderation queue before publication (`US-01`, flow 4a). A moderator sees that the texts are almost identical and hides them with the reason "fake" (`US-07`).
6. After hiding, `S5A` publishes a content-removed event and `S1` removes these reviews from its search index (`US-10`). The cafe score is recomputed without them.
7. Proposed interaction: when `S3` shows an organizer page, it gets the reputation from `S5A`; the program-to-organizer mapping depends on `OQ-04` (`US-11`).
8. A traveler submits a ready photo and a damage description of a heritage site. If the report is suspicious a moderator checks it; after approval `S5A` sends it to `S7` and records acceptance or rejection (`US-12`, `OQ-02`).
9. `S8` requests uploads of a panorama and audio for a virtual tour; `S5A` announces the basic processing result and `S8` keeps the link to the tour. Extra panorama processing depends on `OQ-05` (`US-09`).

### 2.4 Requirement sources

| Source | Type | Summary | Needs found |
| --- | --- | --- | --- |
| Phase 2 description | Service description | Purpose, three work areas, interactions with S1, S2, S3, S4, S7 and S8, research question (comparing two fraud rule sets) and optional place attributes | Service boundary and first capability list; `US-01`, `US-02`, `US-07` to `US-12` |
| Booking.com | Case study | Only a guest who booked and stayed can review, shown as a verified guest. Limitation to avoid: few reviews for some stays (we use a Bayesian average) | Review license (`US-01`), `DE-01` |
| Google Maps | Case study | Review reporting, photo attachment, place attribute questions. Limitation to avoid: no proof of attendance allows fake and bought reviews | `US-02`, `US-06`, `US-13`, `FR-01.1`, `FR-01.6` |
| SnappFood | Case study | Rating only for a real order, one rating per order. Limitation to avoid: a score without a review count can mislead | `FR-01.3`, `FR-01.5`, `FR-08.1` |
| User 1 | Interview (13 Azar 1405), active Google Maps user | Writes after very good or bad experiences; distrusts many short similar five-star reviews; worried that photos reveal location; wants to edit a rating; never learned the result of a report | `US-01`, `US-03`, `US-06`, rules `R1` and `R4`, `FR-02.6`; report-result notification moved to out of scope |
| User 2 | Interview (15 Azar 1405), eco-lodge owner and former review checker at a booking site | Got several one-star reviews from new accounts after a dispute; checked account age, duplicate texts, copied photos; hiding needs a recorded reason; one review per stay prevents most abuse | `US-01`, `US-07`, rules `R3`, `R4`, `R5`, `FR-07.5`, `FR-07.6`, `DE-08` |

## 3. User stories

The 13 stories cover the three work areas: reviews and ratings (`US-01`, `US-03`, `US-04`, `US-05`, `US-08`, `US-11`), media (`US-02`, `US-09`), trust and moderation (`US-06`, `US-07`, `US-10`, `US-12`), and one optional capability (`US-13`).

### US-01: Submit a review with an attendance license

| Field | Value |
| --- | --- |
| Actor | Traveler who completed the "Darband to Shirpala" trail in S4 and received a review license |
| Goal | As a traveler whose attendance is verified, I want to submit my rating and review of the trail so that others can decide based on real experience |
| Priority | Must |
| Dependencies | S2, S3, S4 (license issuing and public key); US-07 |
| Source | Phase 2 (review license); Booking.com; SnappFood; User 1; User 2 |

**Main flow**

1. The user sends a rating from 1 to 5, the review text and the license.
2. The service checks the signature and expiry time of the license with the issuer public key.
3. The service checks that the license ID has not been consumed.
4. The service runs the fraud rules on the review.
5. The service publishes the review, records the license as consumed and updates the trail score.

**Exception flows**

- 1a. The rating is outside 1–5 or the text exceeds 2000 characters: the service rejects the review and states the error.
- 1b. The user already has an active review for this target: the service rejects the new one and suggests editing the previous one.
- 2a. The signature is invalid or the license expired: the service rejects the review.
- 2b. The issuer public key is unavailable: the service rejects temporarily and suggests retrying.
- 2c. Target type, target ID or author ID do not match the license: the review is rejected.
- 3a. The license was already consumed: the service rejects the review.
- 4a. At least one rule fires: the review goes to the moderation queue and the user is told it will be published if a moderator approves it.
- 4b. An attached photo is not ready: submission with that photo is rejected; the user may submit without it. The license is consumed only after the review is stored, including as pending moderation.

**Acceptance criteria**

1. Given a valid unused license and no fired rule, when the user sends rating 4 and a 300-character text, then the review appears in the trail reviews and the review count grows by one.
2. Given rating 6, when the user submits, then the error "rating must be between 1 and 5" is returned and the license is not consumed (1a).
3. Given the user has a published review of this trail, when they submit another with a new license, then it is rejected and the count does not change (1b).
4. Given a license that expired one minute ago, when the user submits, then the review is rejected as "license expired" (2a).
5. Given the S4 public key is not cached and S4 does not answer, when the user submits, then "review submission is temporarily unavailable" is returned and nothing is stored (2b).
6. Given 50 concurrent requests with one license, when all are processed, then exactly one review is stored and the rest are rejected as "license consumed" (3a).
7. Given the review burst rule fires, when the user submits, then the review is not publicly visible and is in the moderation queue (4a).
8. Given a valid license and a 2001-character text, when submitted, then it is rejected and the license is not consumed (1a).
9. Given a forged or altered signature, when submitted, then it is rejected and no review or license consumption is recorded (2a).
10. Given a fraud rule fires, when the review is stored as pending, then the license is consumed in the same transaction and a resubmission is rejected (4a).
11. Given a license for a place, trail or program, when type, target ID and user match it is accepted, and when any differs it is rejected (2c).

### US-02: Attach photos to a review

| Field | Value |
| --- | --- |
| Actor | The same hiker, who photographed ice on the last part of the trail |
| Goal | As a traveler, I want to attach my photos to my review so that others see the real condition of the trail |
| Priority | Must |
| Dependencies | US-01; object storage (MinIO) |
| Source | Phase 2 (media); Google Maps; User 1 |

**Main flow**

1. For each photo the user requests an upload with file type and size.
2. The service returns a temporary upload URL.
3. The user uploads the file directly to storage and confirms.
4. The service creates small and medium versions in the background and removes EXIF metadata from the public versions and the stored original.
5. The user attaches the ready photos while submitting or editing the review.

**Exception flows**

- 1a. File type or size is not allowed: the request is rejected.
- 3a. The upload is not confirmed within 60 minutes: the media expires and the file is deleted.
- 3b. After upload the real type, size and existence are checked; an invalid file is failed and cannot be attached.
- 4a. Processing fails three times in a row: the media is failed and the user learns it from the media status.
- 5a. The user attaches more than 5 media: the extra attachment is rejected.

**Acceptance criteria**

1. Given a JPEG with GPS coordinates, when the upload is confirmed and processed, then 320 px and 1280 px versions are available and exiftool shows no EXIF metadata in them.
2. Given an .exe file or a 20 MB image, when an upload is requested, then no URL is returned and the reason is stated (1a).
3. Given an issued URL not confirmed for 61 minutes, when the cleanup job runs, then the media is expired and the file is not in storage (3a).
4. Given a valid image and a temporary worker error, when processing has tried three times, then the media is failed and the job is in the error queue (4a).
5. Given a review with 5 photos, when a sixth is attached, then it is rejected (5a).
6. Given a .jpeg extension with non-image content or a real size above the limit, when confirmed, then it is rejected and not public (3b).
7. Given a ready photo of the author it attaches to the review; given another user's or a non-ready photo, then it is rejected.
8. Given a failed media, when its owner asks for status, then status and failure reason are returned; an expired media cannot be retrieved.
9. Given a valid file already confirmed, when confirmed again, then no new processing job is created.

### US-03: Edit my review

| Field | Value |
| --- | --- |
| Actor | Traveler who notices days later that the rating was wrong |
| Goal | As the author of a review, I want to edit it so that it reflects my experience correctly |
| Priority | Should |
| Dependencies | US-01; US-07 |
| Source | Google Maps (editing reviews); User 1 |

**Main flow**

1. The author sends a new text or rating.
2. The service keeps the previous version for moderators.
3. The service runs the fraud rules on the new version.
4. The service shows the new version and updates the target score.

**Exception flows**

- 1a. The sender is not the author: the edit is rejected.
- 1b. The review is pending moderation or reported: the edit is rejected.
- 1c. Invalid rating or text is rejected before the version changes.
- 3a. A rule fires: the review goes to the moderation queue.
- 3b. When a review moves to pending, the previous rating leaves the score within 60 seconds.

**Acceptance criteria**

1. Given a published review rated 2, when the author changes it to 4, then within 60 seconds the score uses 4 and a moderator can see the previous version.
2. Given a user who is not the author, when they request an edit, then it is rejected with 403 (1a).
3. Given a reported review, when the author edits it, then the edit is rejected and the text is unchanged (1b).
4. Given a new text 95% similar to another user's review of the same target, when saved, then the review leaves the public list and enters the queue (3a).
5. Given rating 6 or a 2001-character text, when sent, then it is rejected and text, rating and previous version are unchanged (1c).
6. Given a review pending moderation, when edited, then the edit is rejected (1b).
7. Given an edit that triggers moderation, when 60 seconds pass, then neither old nor new rating counts; after approval the new one counts (3b).

### US-04: Delete my review

| Field | Value |
| --- | --- |
| Actor | Traveler who no longer wants an old review shown |
| Goal | As the author of a review, I want to delete it so that I control content published about my experience |
| Priority | Should |
| Dependencies | US-10 |
| Source | Google Maps; Phase 2 (hiding and removal event) |

**Main flow**

1. The author requests deletion.
2. The service marks the review deleted and recomputes the target score without it.
3. The service publishes a content-removed event.

**Exception flows**

- 1a. The sender is not the author: the deletion is rejected.

**Acceptance criteria**

1. Given a published review, when the author deletes it, then it leaves the target list, the count drops by one and a removal event is recorded in the outbox and sent to the registered webhooks.
2. Given a user who is not the author, when they request deletion, then it is rejected with 403 and the review stays visible (1a).
3. Given a reported, pending or hidden review, when the author deletes it, then deletion succeeds, the state is final and it leaves the queue.
4. Given a deletion, then the event is published for all consumers of US-10 and redelivery has no extra effect.

### US-05: View the reviews and score of a target

| Field | Value |
| --- | --- |
| Actor | Traveler choosing between two hiking trails; proposed consumer services S1, S2, S3 and S4 showing a target page (pending coordination) |
| Goal | As a reader, I want to see the score and reviews of a trail so that I choose based on people who were really there |
| Priority | Must |
| Dependencies | US-01 |
| Source | Phase 2 (place scores); Booking.com |

**Main flow**

1. A user or authorized service opens a target page.
2. The service returns the score and review count.
3. The service returns the 20 newest reviews with ready versions of their photos.
4. The user requests another page with `page` and `page_size`.

**Exception flows**

- 2a. The target has no public review: an empty score and count zero are returned.

**Acceptance criteria**

1. Given a trail with 25 published, 2 pending and 1 hidden review, when page one is requested, then 20 reviews come newest first, the count is 25 and none of the other three appear.
2. Given a trail with no published review, when its page is opened, then an empty score and count zero are returned without error (2a).
3. Given a reported review, then it stays in the public list and score until a moderator decides; pending or hidden reviews are not shown.
4. Given an authorized S1, S2, S3 or S4, when it asks, then it gets the same public list and ready media URLs and no private data.
5. Given 25 reviews and `page_size` 20, when page two is requested, then 5 reviews are returned with `count` 25 and `next` null; page three, zero or negative returns 404; order is by time then ID, and non-public content is never returned.

### US-06: Report an inappropriate review

| Field | Value |
| --- | --- |
| Actor | Traveler who finds an advertising review on a lodge |
| Goal | As a logged-in user, I want to report an inappropriate review so that a moderator checks it |
| Priority | Should |
| Dependencies | US-07 |
| Source | Google Maps (reporting); Phase 2 (moderation queue); User 1 |

**Main flow**

1. The user reports the review with a reason from a fixed list (offensive, advertising, irrelevant, fake).
2. The service stores the report.
3. On the third report from distinct users the service marks the review reported and queues it.

**Exception flows**

- 1a. The user already reported this review: the new report is ignored and the user is told it was already recorded.
- 1b. An unauthenticated user, a reason outside the list or a non-public review is rejected.

**Acceptance criteria**

1. Given a published review with two reports from two users, when a third user reports it, then it is reported and appears in the queue.
2. Given a user who reported this review, when they report again, then the reporter count does not change (1a).
3. Given a reason outside the list, then it is rejected and nothing is stored (1b).
4. Given an unauthenticated user, then the request is rejected with 401 (1b).
5. Given a hidden, deleted or pending review, when reported, then it is rejected and the count is unchanged (1b).

### US-07: Moderate suspicious and reported items

| Field | Value |
| --- | --- |
| Actor | Moderator who checks the queue daily |
| Goal | As a moderator, I want to review suspicious items and decide on them so that fake reviews are removed before affecting scores |
| Priority | Must |
| Dependencies | Authentication service (moderator role); US-10 |
| Source | Phase 2 (human moderation queue); User 2 |

**Main flow**

1. The moderator sees the queue ordered by entry time, with fired rules or reports.
2. The moderator opens an item with its previous versions and private media metadata.
3. The moderator approves it, hides it with a reason, or dismisses its reports.
4. The service changes the state and publishes an event when hidden; approving a pending review publishes it.

**Exception flows**

- 1a. The user lacks the moderator role: access to the queue is rejected.
- 3a. Hiding without a reason is rejected.
- 4a. If the author of a hidden review appeals for the first time within 14 days, the review returns to the queue.

**Acceptance criteria**

1. Given a pending review, when a moderator approves it, then it appears in the public list and counts in the score.
2. Given a user without the moderator role, when they request the queue, then 403 is returned (1a).
3. Given a reported review, when hidden without a reason, then the request is rejected and the state is unchanged (3a).
4. Given a review hidden 10 days ago with no appeal, when the author appeals, then it enters the queue; a second appeal is rejected (4a).
5. Given an appeal on day 15, by a non-author, or a second appeal within the window, then each is rejected (4a).
6. Given a ready media, when a moderator hides it with a reason, then all versions become unavailable, the US-10 event is published and reason and time are recorded.
7. Given a suspicious damage report, when approved it is sent to S7; when rejected it is marked rejected and not sent (conditional on OQ-02).
8. Given equal entry times, then the queue is ordered by ID.

### US-08: Get target scores in bulk

| Field | Value |
| --- | --- |
| Actor | S1 when ranking search results and S2 when building a trip plan |
| Goal | As S1 or S2, I want the scores and review counts of a list of targets in one request so that I rank places without dozens of requests |
| Priority | Must |
| Dependencies | US-01 |
| Source | Phase 2 (scores for S1 and S2); course example "scores of a list of restaurants" |

**Main flow**

1. S1 or S2 sends a list of up to 100 target types and IDs.
2. The service returns the score and public review count of each target.

**Exception flows**

- 1a. More than 100 IDs: the whole request is rejected.
- 2a. A target without public reviews gets an empty score and count zero.

**Acceptance criteria**

1. Given 40 places of which 30 have reviews, when S2 asks, then 40 rows are returned and 10 have an empty score and count zero (2a).
2. Given a list of 101, when S2 sends it, then it is rejected with 400 and the maximum size (1a).
3. Given the same 40 from an authorized S1, then the same response is returned.
4. Given an unknown target type or malformed ID the request is rejected; a well-formed ID unknown to S5A returns "existence not verified" without a score, while a verified target without reviews has count zero (AS-02).

### US-09: Upload media for another service

| Field | Value |
| --- | --- |
| Actor | S4 (trail photo), S7 (heritage photo) and S8 (panorama and audio of a virtual tour) |
| Goal | As S4, S7 or S8, I want S5A to store and process a file on behalf of the user and tell me the result so that I keep only a media link |
| Priority | Must |
| Dependencies | S4, S7, S8 (consumers and their webhook addresses) |
| Source | Phase 2 (media agreement with S4, S7, S8) |

**Main flow**

1. The requesting service asks for an upload on behalf of the user with file type and size.
2. S5A returns a media ID and a temporary upload URL.
3. The user uploads and confirms, and S5A processes the file.
4. S5A publishes a "media ready" event for that service.
5. The service gets the public version URLs from S5A.

**Exception flows**

- 1a. The requesting service is not authenticated: the request is rejected.
- 3a. Processing fails: S5A publishes a "media failed" event.
- 4a. The webhook of the service does not answer: the event is kept and sent again later.

**Acceptance criteria**

1. Given a valid request from S7, when processing ends, then a "media ready" event with the media ID and S7 as link owner is published and two version URLs are returned.
2. Given a request without service credentials, then it is rejected with 401 (1a).
3. Given a valid audio file and temporary worker errors, when processing fails three times, then "media failed" is published (3a).
4. Given the S7 webhook is down when processing ends, when it is back, then "media ready" is delivered within 2 minutes (4a).
5. Images are tested for S4 and S7 and audio and panorama (basic processing) for S8; the result event goes only to the requester.
6. Another service cannot register or delete media it does not own; reading public versions is allowed.
7. Public URLs exist only for ready and allowed media; failed, hidden or deleted media have none.
8. Panoramas up to 50 MB and audio up to 20 MB are tested as in DE-09; further panorama processing depends on agreement with S8.

### US-10: Learn that content was removed

| Field | Value |
| --- | --- |
| Actor | S1, S2, S4, S7 and S8, which show content in their index, map or UI |
| Goal | As a consumer service, I want to learn that a review or media was hidden or deleted so that I stop showing it |
| Priority | Must |
| Dependencies | S1, S2, S4, S7, S8 (consumers and their webhook addresses) |
| Source | Phase 2 (hiding and removal event) |

**Main flow**

1. A review or media is hidden or deleted.
2. S5A sends a webhook (HTTP POST) with a unique ID, content type and ID, target, new status, general cause, time and status version.
3. Each consumer removes the content from its index, cache or UI (tested on the consumer side by agreement).

**Exception flows**

- 2a. While a consumer webhook is unavailable the event stays in the outbox; a duplicate has no extra effect and an older version does not override a newer state.

**Acceptance criteria**

1. Given a published review, when a moderator hides it, then within 60 seconds an event with the review ID, type "review" and target ID is sent to each registered webhook.
2. Given a consumer webhook is down for 10 minutes and 20 items are hidden, when it returns, then all 20 events are delivered within 2 minutes (2a).
3. Given review deletion, media hiding and media deletion, then each produces an event for all five consumers.
4. Given an integration test, when a consumer receives the event it removes the content; redelivery or an old version changes nothing.
5. Given a delayed event, then a direct status request does not show the removed content.

### US-11: Get organizer reputation

| Field | Value |
| --- | --- |
| Actor | S3 when showing the programs of a nature tour organizer |
| Goal | As S3, I want the reputation of an organizer so that participants know the quality of past programs before registering |
| Priority | Should |
| Dependencies | S3 (organizer ID in the license; OQ-04) |
| Source | Phase 2 (organizer reputation for S3) |

**Main flow**

1. S3 sends the organizer ID.
2. S5A pools the public reviews of all their programs into one set, applies the `DE-01` formula once to that set and returns the result with the count.

**Exception flows**

- 2a. No public review: an empty reputation and count zero are returned.

**Acceptance criteria**

1. Given an organizer with two programs and 12 published reviews, when S3 asks, then `count` is 12 and the reputation is (5 × m + sum of the 12 ratings) / (5 + 12), where m is the mean rating of all public reviews of all programs; per-program scores are not averaged.
2. Given a new organizer without reviews, then an empty reputation and count zero are returned (2a).
3. Given an organizer with programs but no public review, then an empty reputation and count zero are returned.
4. Given no valid program-to-organizer mapping, then "reputation not available" is returned and no review is attributed to a wrong organizer (conditional on OQ-04).

### US-12: Report damage to a heritage site

| Field | Value |
| --- | --- |
| Actor | Traveler who saw a collapsed wall in a historical caravanserai |
| Goal | As a traveler, I want to report damage with a photo so that the site status in S7 is updated and officials are informed |
| Priority | Should |
| Dependencies | S7; US-09; OQ-02 |
| Source | Phase 2 (damage reports to S7) |

**Main flow**

1. The user selects the site by its S7 ID and submits a description and at least one ready photo.
2. S5A stores the report and runs the fraud rules.
3. S5A publishes a damage report event for S7.
4. S7 announces acceptance.

**Exception flows**

- 1a. No ready photo: the report is rejected.
- 2a. A rule fires: the report goes to the moderation queue before sending.
- 4a. S7 rejects the report as an invalid site: it is marked rejected and the user can see it.

**Acceptance criteria**

1. Given a report with a description and one ready photo and no fired rule, when submitted, then an event with site ID, description and photo URL is published.
2. Given a report without a photo, then it is rejected and no event is published (1a).
3. Given a duplicate image and active R5, when submitted, then the report is in the queue and no event is published (2a).
4. Given an "invalid site" answer from S7, when it arrives, then the report is rejected (4a).
5. Given a pending report approved by a moderator, then it awaits S7 and one event is published; moderator rejection creates no event for S7.
6. Given S7 accepts, then the status is accepted and visible in the author's reports; a duplicate answer has no effect.
7. Given the S7 webhook is unavailable, then the report stays awaiting S7 and is sent after recovery; rejected or accepted reports are not resent.

### US-13: Answer an accessibility attribute of a place

| Field | Value |
| --- | --- |
| Actor | Traveler who visited a museum with a wheelchair user |
| Goal | As a traveler, I want to record that the museum entrance suits wheelchairs so that other families know before going |
| Priority | Could |
| Dependencies | US-01; Facilities & Transportation (OQ-01) |
| Source | Phase 2 (place attributes); Google Maps |

**Main flow**

1. A user with a published review of the place answers yes or no to an attribute from a fixed list.
2. The service stores the answer.
3. When at least 3 distinct users answered and at least 75% agree, the service confirms the attribute.

**Exception flows**

- 1a. The user has no published review of the place: the answer is rejected.
- 3a. Answers disagree: the attribute stays unconfirmed.

**Acceptance criteria**

1. Given three "yes" answers from three users with published reviews, when the third is stored, then "wheelchair-accessible entrance" is confirmed as "yes".
2. Given a user without a review of the place, when they answer, then it is rejected (1a).
3. Given two "yes" and two "no", when the fourth is stored, then the attribute stays unconfirmed (3a).
4. Given 3 answers with 2 agreeing it is not confirmed; given 4 answers with 3 agreeing (75%) it is confirmed.
5. Given OQ-01 is resolved, then both authorized services get the confirmed value and answer count; unconfirmed attributes are not returned as final.

## 4. State model

Main entity: Review. The state list is closed: published, pending moderation, reported, hidden and deleted. "Deleted" is final. A hidden review returns to the queue only once, by an appeal of its author within 14 days; after that no further appeal is accepted, but the author may still delete it. A submission with an invalid license creates no review and therefore has no state.

| Current state | Trigger | Next state | Requirement |
| --- | --- | --- | --- |
| Start | Submission with a valid license and no fired rule | Published | FR-01.7 |
| Start | Submission with a valid license and at least one fired rule | Pending moderation | FR-01.9 |
| Pending moderation | Moderator approves | Published | FR-07.2 |
| Pending moderation | Moderator hides with a reason | Hidden | FR-07.3 |
| Published | Third report from distinct users | Reported | FR-06.3 |
| Reported | Moderator dismisses the reports | Published | FR-07.4 |
| Reported | Moderator hides with a reason | Hidden | FR-07.3 |
| Published | Moderator hides with a reason | Hidden | FR-07.3 |
| Published | Author edits and no rule fires | Published | FR-03.1 |
| Published | Author edits and at least one rule fires | Pending moderation | FR-03.1 |
| Hidden | First appeal of the author within 14 days | Pending moderation | FR-07.6 |
| Published, reported, pending or hidden | Author deletes | Deleted | FR-04.1 |
| Hidden | Appeal after 14 days, second appeal or non-author | Hidden (appeal rejected) | FR-07.6 |

### Media state model

"Expired", "failed" and "deleted" are final. Hidden media cannot be shown and can only be deleted.

| Current state | Trigger | Next state | Requirement |
| --- | --- | --- | --- |
| Start | Upload URL issued | Awaiting upload | FR-02.1 |
| Awaiting upload | Upload confirmed | Processing | FR-02.3 |
| Awaiting upload | 60 minutes without confirmation | Expired | FR-02.10 |
| Awaiting upload | Confirmed file has an invalid real type or size | Failed | FR-02.12 |
| Processing | All versions and required processing done (for images, EXIF removal and pHash) | Ready | FR-02.4 to FR-02.9 |
| Processing | Three temporary failures or a permanent error | Failed | FR-02.8 |
| Ready | Moderator hides with a reason | Hidden | FR-07.7 |
| Ready or hidden | Deletion by the authorized uploader or link-owner service | Deleted | FR-09.4 |

### Damage report state model (proposed, conditional on OQ-02)

"Accepted" and "rejected" are final. A report without a ready image is never created, and a repeated S7 answer does not change a final state.

| Current state | Trigger | Next state | Requirement |
| --- | --- | --- | --- |
| Start | Valid submission without a fraud flag | Awaiting S7 | FR-12.1, FR-12.3 |
| Start | Valid submission with a fraud flag | Pending moderation | FR-12.1 |
| Pending moderation | Moderator approves | Awaiting S7 | FR-12.5, FR-12.3 |
| Pending moderation | Moderator rejects with a reason | Rejected | FR-12.5 |
| Awaiting S7 | S7 accepts | Accepted | FR-12.4 |
| Awaiting S7 | S7 rejects | Rejected | FR-12.4 |
| Awaiting S7 | S7 webhook unavailable or delayed answer | Awaiting S7 | FR-10.2 |

## 5. Functional requirements

### Fraud detection rules

`FR-01.6` runs the rules of the active set. Set A holds only behavior rules; set B also adds content rules. Comparing them is the research question of the service (`NFR-12`).

| ID | Name | Condition | Set |
| --- | --- | --- | --- |
| R1 | Review burst | At least 10 reviews for one target in the last 60 minutes | A and B |
| R2 | Prolific author | More than 5 reviews from one user in the last 24 hours | A and B |
| R3 | New account with extreme rating | The user's first activity in S5 was less than 24 hours ago and the rating is 1 or 5 | A and B |
| R4 | Duplicate text | Cosine similarity of at least 0.9 with another user's review of the same target in the last 7 days | B |
| R5 | Duplicate photo | pHash distance of at most 5 between an attached photo and another user's photo | B |

### FR-01.1: License verification

| Field | Value |
| --- | --- |
| Description | WHEN a review is submitted, the service SHALL check the license signature, authorized issuer, expiry time, user ID, target type and target ID against the request. |
| Trigger | Review submission |
| Preconditions | The issuer is S2, S3 or S4. Final format and algorithm depend on OQ-03 and AS-01. |
| Postconditions | The verification result is known; no data changes. |
| Inputs | License, authenticated user ID, target type and ID |
| Outputs | Valid, or invalid with a reason |
| Priority | Must |
| Verification | Test: valid license of each issuer; different target type, ID and user |
| Related story | US-01 |

### FR-01.2: Reject invalid license

| Field | Value |
| --- | --- |
| Description | IF the signature, expiry, issuer or the user and target match is invalid, THEN the service SHALL reject the review submission. |
| Trigger | Invalid result of FR-01.1 |
| Preconditions | — |
| Postconditions | No review is stored and the license is not consumed. |
| Inputs | License, user ID, target type and ID |
| Outputs | Error "invalid signature" or "license expired" |
| Priority | Must |
| Verification | Test: forged signature, expired license, unauthorized issuer, target or user mismatch |
| Related story | US-01 |

### FR-01.3: Prevent license reuse

| Field | Value |
| --- | --- |
| Description | IF the unique ID of the license was already consumed, THEN the service SHALL reject the review. |
| Trigger | Submission with a valid license |
| Preconditions | The license passed FR-01.1. |
| Postconditions | No review is stored. |
| Inputs | License unique ID |
| Outputs | Error "license consumed" |
| Priority | Must |
| Verification | Test: 50 concurrent requests with one license; exactly one stored and one consumption |
| Related story | US-01 |

### FR-01.4: Validate review content

| Field | Value |
| --- | --- |
| Description | The service SHALL accept only a review whose rating is an integer from 1 to 5 and whose text is at most 2000 characters. |
| Trigger | Submission or edit of a review |
| Preconditions | — |
| Postconditions | An invalid review is not stored and the license is not consumed. |
| Inputs | Rating, text |
| Outputs | Acceptance or a specific error |
| Priority | Must |
| Verification | Test: ratings 0, 6 and non-integer; texts of 2000 and 2001 characters; on submit and edit |
| Related story | US-01, US-03 |

### FR-01.5: One active review per target

| Field | Value |
| --- | --- |
| Description | IF the user has a review of the same target in any state other than deleted, even after final hiding, THEN the service SHALL reject a new review (DE-08). |
| Trigger | Review submission |
| Preconditions | The license is valid. |
| Postconditions | The new review is not stored and the license is not consumed. |
| Inputs | User ID, target type and ID |
| Outputs | Error with the ID of the existing review |
| Priority | Must |
| Verification | Test |
| Related story | US-01 |

### FR-01.6: Run fraud rules

| Field | Value |
| --- | --- |
| Description | WHEN a review passes license and content validation, the service SHALL run the rules of the active set before publication (R5 only on valid ready attached photos with a pHash; DE-10). |
| Trigger | The review passed FR-01.1 to FR-01.5 |
| Preconditions | The active set is defined and all attached media are ready and valid (FR-02.9, FR-02.11). |
| Postconditions | The list of fired rules is recorded for the review. |
| Inputs | Review, author and target history, media IDs and pHash of ready images |
| Outputs | List of fired rules (may be empty) |
| Priority | Must |
| Verification | Test: R1 to R5; duplicate photo, no photo and non-ready photo in set B |
| Related story | US-01 |

### FR-01.7: Publish a clean review

| Field | Value |
| --- | --- |
| Description | WHEN no rule fires for a review, the service SHALL store it in the published state. |
| Trigger | Empty rule list from FR-01.6 |
| Preconditions | — |
| Postconditions | The review is published. |
| Inputs | Review |
| Outputs | Review ID and state |
| Priority | Must |
| Verification | Test |
| Related story | US-01 |

### FR-01.8: Record license consumption

| Field | Value |
| --- | --- |
| Description | WHEN a review is stored, the service SHALL record its license ID as consumed in the same transaction. |
| Trigger | Review stored by FR-01.7 or FR-01.9 |
| Preconditions | — |
| Postconditions | Consumption and storing are atomic; a failed transaction rolls back both. |
| Inputs | License unique ID |
| Outputs | — |
| Priority | Must |
| Verification | Test |
| Related story | US-01 |

### FR-01.9: Hold a suspicious review

| Field | Value |
| --- | --- |
| Description | IF at least one rule fires for a review, THEN the service SHALL store it in the pending moderation state. |
| Trigger | Non-empty rule list from FR-01.6 |
| Preconditions | — |
| Postconditions | The review is in the moderation queue and not shown (FR-05.3). |
| Inputs | Review, fired rules |
| Outputs | Review ID and the message "published after moderation" |
| Priority | Must |
| Verification | Test: fired rule, queue entry, not shown, license consumed in the same transaction |
| Related story | US-01 |

### FR-01.10: Behavior without issuer key

| Field | Value |
| --- | --- |
| Description | IF no valid trusted public key is available, including an unknown or expired key during rotation, THEN the service SHALL reject the review submission (DE-07, AS-01, OQ-03). |
| Trigger | Review submission |
| Preconditions | — |
| Postconditions | No review is stored (fail-closed). |
| Inputs | License |
| Outputs | Error 503 with a retry message |
| Priority | Must |
| Verification | Test: simulated issuer switched off |
| Related story | US-01 |

### FR-02.1: Issue upload URL

| Field | Value |
| --- | --- |
| Description | WHEN an authorized user or service requests an upload of an allowed type and size, the service SHALL return a signed upload URL valid for 15 minutes (DE-06, DE-09). |
| Trigger | Upload request |
| Preconditions | The requester is authenticated. |
| Postconditions | The media is awaiting upload. |
| Inputs | File type, size, user ID, owner service |
| Outputs | Media ID and upload URL |
| Priority | Must |
| Verification | Test |
| Related story | US-02, US-09 |

### FR-02.2: Reject disallowed file

| Field | Value |
| --- | --- |
| Description | IF the declared type or size does not satisfy DE-09, THEN the service SHALL reject the request before issuing a URL (the real type and size are checked by FR-02.12). |
| Trigger | Upload request |
| Preconditions | — |
| Postconditions | No media is created. |
| Inputs | File type, size |
| Outputs | Error with reason |
| Priority | Must |
| Verification | Test |
| Related story | US-02 |

### FR-02.3: Start media processing

| Field | Value |
| --- | --- |
| Description | WHEN a media upload is confirmed, the service SHALL put its processing job on the background queue. |
| Trigger | Upload confirmation |
| Preconditions | The owner is authenticated; the file exists, its real type and size match the declaration (FR-02.12) and the confirmation deadline has not passed. |
| Postconditions | The media is processing; a repeated confirmation creates no new job. |
| Inputs | Media ID |
| Outputs | — |
| Priority | Must |
| Verification | Test: missing file, different size, repeated confirmation, confirmation after expiry |
| Related story | US-02, US-09 |

### FR-02.4: Create image versions

| Field | Value |
| --- | --- |
| Description | WHEN a normal image is processed, the service SHALL create WebP versions with a long side of 320 and 1280 pixels (for panoramas, only storage and a small version without tiling are assumed until OQ-05). |
| Trigger | Processing job run |
| Preconditions | The media is processing. |
| Postconditions | The media is ready after all processing, including EXIF removal and pHash. |
| Inputs | Original file |
| Outputs | Two public versions |
| Priority | Must |
| Verification | Test |
| Related story | US-02, US-09 |

### FR-02.5: Create audio version

| Field | Value |
| --- | --- |
| Description | WHEN a valid MP3, M4A or OGG file within the DE-09 limit is processed, the service SHALL produce a compressed 96 kbit/s version (proposed OGG output; S8 need tracked in OQ-05). |
| Trigger | Processing job run |
| Preconditions | The media is processing. |
| Postconditions | The media is ready after the audio version is complete and private metadata is removed from the public version. |
| Inputs | Original file |
| Outputs | One public version |
| Priority | Should |
| Verification | Test |
| Related story | US-09 |

### FR-02.6: Remove metadata from public versions

| Field | Value |
| --- | --- |
| Description | The service SHALL NOT keep any EXIF metadata in public versions or in the stored original of an image after capture time and place have been extracted. |
| Trigger | — |
| Preconditions | — |
| Postconditions | — |
| Inputs | — |
| Outputs | — |
| Priority | Must |
| Verification | Test: check public versions and the stored original with exiftool |
| Related story | US-02 |

### FR-02.7: Keep capture time and place private

| Field | Value |
| --- | --- |
| Description | WHEN an image is processed, the service SHALL store capture time and coordinates from EXIF in the private metadata table (NFR-08). |
| Trigger | Processing job run |
| Preconditions | Valid image; a missing EXIF field is left empty and processing continues. |
| Postconditions | The metadata is visible only to moderators (NFR-07). |
| Inputs | Original file |
| Outputs | Private metadata record |
| Priority | Should |
| Verification | Test |
| Related story | US-02, US-07 |

### FR-02.8: Processing failure

| Field | Value |
| --- | --- |
| Description | IF processing fails a third time on temporary errors or on a permanent error, THEN the service SHALL mark the media failed (retries after 30 and 60 seconds, DE-11; permanent errors are not retried). |
| Trigger | Third failed processing job or permanent error |
| Preconditions | — |
| Postconditions | The failed media is in the error queue; the owner learns it from the status and the requesting service from the result event; a new upload is allowed. |
| Inputs | Media ID |
| Outputs | Status "failed" with reason |
| Priority | Must |
| Verification | Test: three temporary failures, invalid file, status read by owner |
| Related story | US-02, US-09 |

### FR-02.9: Store perceptual hash

| Field | Value |
| --- | --- |
| Description | WHEN an image is processed, the service SHALL store its perceptual hash (pHash). |
| Trigger | Processing job run |
| Preconditions | Valid processed image; the pHash is stored before the media becomes ready. |
| Postconditions | The hash is available to rule R5. |
| Inputs | Original file |
| Outputs | 64-bit hash |
| Priority | Should |
| Verification | Test |
| Related story | US-02 |

### FR-02.10: Upload expiry

| Field | Value |
| --- | --- |
| Description | IF an upload is not confirmed within 60 minutes after the URL was issued, THEN the service SHALL mark the media expired. |
| Trigger | Periodic cleanup job |
| Preconditions | The media is awaiting upload. |
| Postconditions | Any file is removed from storage. |
| Inputs | — |
| Outputs | — |
| Priority | Should |
| Verification | Test: after 60 minutes the file is deleted and later confirmation and retrieval are rejected |
| Related story | US-02 |

### FR-02.11: Media limit per review

| Field | Value |
| --- | --- |
| Description | The service SHALL attach media to a review only as part of submitting or editing it, and at most 5 ready media owned by its author. |
| Trigger | Media attachment |
| Preconditions | The media is ready and its uploader is the review author. |
| Postconditions | — |
| Inputs | Review ID, media ID |
| Outputs | Acceptance or error (non-ready or foreign media are rejected) |
| Priority | Should |
| Verification | Test: 5 and 6 media, other owner, non-ready state |
| Related story | US-02 |

### FR-02.12: Validate the real file

| Field | Value |
| --- | --- |
| Description | WHEN an upload is confirmed, the service SHALL check file existence, real type and real size against DE-09 and the declared data before processing. |
| Trigger | Upload confirmation |
| Preconditions | The owner request is valid. |
| Postconditions | An invalid file is failed and not public; a missing file stays pending until the confirmation deadline. |
| Inputs | Media ID and real file |
| Outputs | Validation result |
| Priority | Must |
| Verification | Test: fake content, different size, missing file |
| Related story | US-02, US-09 |

### FR-02.13: View media status

| Field | Value |
| --- | --- |
| Description | WHEN the owner of a media requests its status, the service SHALL return the processing status and failure reason. |
| Trigger | Status request |
| Preconditions | The owner is authenticated. |
| Postconditions | No data changes. |
| Inputs | Media ID |
| Outputs | Status and general failure reason |
| Priority | Must |
| Verification | Test: ready, failed, expired and unauthorized owner |
| Related story | US-02, US-09 |

### FR-03.1: Recheck after edit

| Field | Value |
| --- | --- |
| Description | WHEN the author edits a published review, the service SHALL run the fraud rules again on the new version. |
| Trigger | Edit submitted |
| Preconditions | The review is published and FR-01.4 holds. |
| Postconditions | If a rule fires the review becomes pending and the old rating leaves the score within 60 seconds; otherwise the new version is published and the score updated. |
| Inputs | New text, rating or attached media |
| Outputs | Review state |
| Priority | Should |
| Verification | Test |
| Related story | US-03 |

### FR-03.2: Keep previous version

| Field | Value |
| --- | --- |
| Description | WHEN a review is edited, the service SHALL keep its previous version for moderators. |
| Trigger | Edit submitted |
| Preconditions | — |
| Postconditions | The previous version is in the review history. |
| Inputs | Review |
| Outputs | — |
| Priority | Should |
| Verification | Test |
| Related story | US-03, US-07 |

### FR-03.3: Only the author edits or deletes

| Field | Value |
| --- | --- |
| Description | The service SHALL NOT accept an edit or deletion of a review from a user other than its author. |
| Trigger | — |
| Preconditions | — |
| Postconditions | — |
| Inputs | User ID |
| Outputs | Error 403 |
| Priority | Must |
| Verification | Test |
| Related story | US-03, US-04 |

### FR-03.4: Edit lock during moderation

| Field | Value |
| --- | --- |
| Description | WHILE a review is pending moderation or reported, the service SHALL NOT accept an edit of it. |
| Trigger | — |
| Preconditions | — |
| Postconditions | — |
| Inputs | — |
| Outputs | Error with reason |
| Priority | Should |
| Verification | Test |
| Related story | US-03 |

### FR-04.1: Delete review

| Field | Value |
| --- | --- |
| Description | WHEN the author deletes a review, the service SHALL set it to the deleted state. |
| Trigger | Delete request |
| Preconditions | The requester is the author and the review is in one of the four non-deleted states. |
| Postconditions | The review is not shown and does not count in the score. |
| Inputs | Review ID |
| Outputs | Deletion confirmation |
| Priority | Should |
| Verification | Test: delete in all four states, non-author rejected, repeat without extra effect |
| Related story | US-04 |

### FR-05.1: List target reviews

| Field | Value |
| --- | --- |
| Description | WHEN a reader or a proposed authorized service (S1, S2, S3, S4) requests the reviews of a target, the service SHALL return its public reviews in pages selected by `page` and `page_size` (default 20, maximum 100), ordered by time descending then ID. |
| Trigger | User or service request |
| Preconditions | — |
| Postconditions | No data changes; non-public items are excluded. |
| Inputs | Target type and ID, `page`, `page_size` |
| Outputs | `count`, `next`, `previous` and `results` (rating, text, date, ready media URL); error 404 for a page that does not exist |
| Priority | Must |
| Verification | Test: pages 1 and 2, last page, page out of range, `page_size`, equal times, authorized service |
| Related story | US-05 |

### FR-05.2: Compute target score

| Field | Value |
| --- | --- |
| Description | The service SHALL compute the target score as the Bayesian average of its public (published and reported) reviews, so that a report alone does not change the score (DE-01). |
| Trigger | — |
| Preconditions | — |
| Postconditions | — |
| Inputs | Review ratings |
| Outputs | Score and review count |
| Priority | Must |
| Verification | Test |
| Related story | US-05, US-08 |

### FR-05.3: Hide non-public reviews

| Field | Value |
| --- | --- |
| Description | WHILE a review is pending moderation, hidden or deleted, the service SHALL NOT return it in public lists. |
| Trigger | — |
| Preconditions | — |
| Postconditions | — |
| Inputs | — |
| Outputs | — |
| Priority | Must |
| Verification | Test |
| Related story | US-05 |

### FR-05.4: Update score

| Field | Value |
| --- | --- |
| Description | WHEN a rating or the membership of a review in the public set changes, the service SHALL update the target score within 60 seconds (published to reported and back do not change it). |
| Trigger | State change or edit of a review |
| Preconditions | — |
| Postconditions | The new score is stored. |
| Inputs | Target ID |
| Outputs | New score |
| Priority | Must |
| Verification | Test |
| Related story | US-01, US-03, US-04, US-07 |

### FR-06.1: Record a report

| Field | Value |
| --- | --- |
| Description | WHEN a user reports a review with a reason from the fixed list, the service SHALL record the report. |
| Trigger | Report submitted |
| Preconditions | The user is logged in and the review is published or reported. |
| Postconditions | The report is stored. |
| Inputs | Review ID, reason |
| Outputs | Confirmation |
| Priority | Should |
| Verification | Test: invalid reason, unauthenticated user, non-public review, valid report |
| Related story | US-06 |

### FR-06.2: Ignore duplicate report

| Field | Value |
| --- | --- |
| Description | IF the user already reported the same review, THEN the service SHALL ignore the new report. |
| Trigger | Report submitted |
| Preconditions | — |
| Postconditions | The reporter count does not change. |
| Inputs | User ID, review ID |
| Outputs | Message "your report was already recorded" |
| Priority | Should |
| Verification | Test |
| Related story | US-06 |

### FR-06.3: Report threshold

| Field | Value |
| --- | --- |
| Description | WHEN the number of distinct reporters of a published review reaches 3, the service SHALL set it to the reported state (DE-05). |
| Trigger | Report recorded |
| Preconditions | — |
| Postconditions | The review is in the moderation queue and still shown. |
| Inputs | Review ID |
| Outputs | — |
| Priority | Should |
| Verification | Test |
| Related story | US-06 |

### FR-07.1: Show moderation queue

| Field | Value |
| --- | --- |
| Description | WHEN a moderator requests the queue, the service SHALL return pending and reported reviews, ready media referred for review and suspicious damage reports (OQ-02) with item type, reason and last queue entry time, ordered by time then ID. |
| Trigger | Moderator request |
| Preconditions | The user has the moderator role (NFR-07). |
| Postconditions | No data changes. |
| Inputs | — |
| Outputs | Queue items, paged with `page` and `page_size` (`count`, `next`, `previous`, `results`) |
| Priority | Must |
| Verification | Test |
| Related story | US-07, US-12 |

### FR-07.2: Approve review

| Field | Value |
| --- | --- |
| Description | WHEN a moderator approves a pending review, the service SHALL set it to published. |
| Trigger | Moderator decision |
| Preconditions | The user has the moderator role. |
| Postconditions | The review is published and the decision is recorded with time and moderator. |
| Inputs | Review ID |
| Outputs | New state |
| Priority | Must |
| Verification | Test |
| Related story | US-07 |

### FR-07.3: Hide review

| Field | Value |
| --- | --- |
| Description | WHEN a moderator hides a review with a reason, the service SHALL set it to hidden. |
| Trigger | Moderator decision |
| Preconditions | The requester is a moderator; the review is published, reported or pending. |
| Postconditions | The decision is recorded with time, moderator and reason. |
| Inputs | Review ID, reason |
| Outputs | New state |
| Priority | Must |
| Verification | Test |
| Related story | US-07 |

### FR-07.4: Dismiss reports

| Field | Value |
| --- | --- |
| Description | WHEN a moderator dismisses the reports of a reported review, the service SHALL return it to published. |
| Trigger | Moderator decision |
| Preconditions | The requester is a moderator; the review is reported. |
| Postconditions | Earlier reports are closed. |
| Inputs | Review ID |
| Outputs | New state |
| Priority | Should |
| Verification | Test |
| Related story | US-07 |

### FR-07.5: Require a hiding reason

| Field | Value |
| --- | --- |
| Description | IF a moderator requests hiding without a reason, THEN the service SHALL reject the request. |
| Trigger | Moderator decision |
| Preconditions | The requester is a moderator. |
| Postconditions | The state does not change. |
| Inputs | — |
| Outputs | Error |
| Priority | Must |
| Verification | Test |
| Related story | US-07 |

### FR-07.6: Appeal a hiding

| Field | Value |
| --- | --- |
| Description | WHEN the author of a hidden review appeals for the first time in the life of the review and within 14 days of hiding, the service SHALL move it to pending moderation. |
| Trigger | Appeal submitted |
| Preconditions | The appellant is the author. |
| Postconditions | The appeal right is consumed; late, repeated or non-author appeals are rejected without change. |
| Inputs | Review ID, appeal text |
| Outputs | Confirmation |
| Priority | Should |
| Verification | Test: day 14 and 15, non-author appeal, second appeal |
| Related story | US-07 |

### FR-07.7: Hide media

| Field | Value |
| --- | --- |
| Description | WHEN a moderator hides a media with a reason, the service SHALL set it to hidden. |
| Trigger | Moderator decision |
| Preconditions | The media is ready, the requester is a moderator and a reason is given. |
| Postconditions | All public URLs and versions become unavailable and the FR-10.1 event is recorded. |
| Inputs | Media ID, reason |
| Outputs | New state |
| Priority | Must |
| Verification | Test: access to all versions before and after hiding, and event received |
| Related story | US-07, US-10 |

### FR-08.1: Bulk target scores

| Field | Value |
| --- | --- |
| Description | WHEN an authenticated S1 or S2 sends a list of up to 100 targets, the service SHALL return the public score and review count of each (an invalid type or ID format rejects the request; a well-formed unverified ID is returned with that status and no score, AS-02). |
| Trigger | Service request |
| Preconditions | The requesting service is authenticated. |
| Postconditions | No data changes. |
| Inputs | List of target types and IDs |
| Outputs | Score and count per target |
| Priority | Must |
| Verification | Test: both services, 100 and 101 targets, invalid type, unverified target |
| Related story | US-08 |

### FR-08.2: Target without reviews

| Field | Value |
| --- | --- |
| Description | WHEN a verified target has no public review, the service SHALL return an empty score and count zero (a target with unverified existence is marked with a separate status). |
| Trigger | Score request |
| Preconditions | — |
| Postconditions | — |
| Inputs | Target ID |
| Outputs | Empty score, count zero |
| Priority | Must |
| Verification | Test |
| Related story | US-05, US-08 |

### FR-08.3: Reject large list

| Field | Value |
| --- | --- |
| Description | IF the requested list has more than 100 IDs, THEN the service SHALL reject the whole request. |
| Trigger | Score request |
| Preconditions | — |
| Postconditions | — |
| Inputs | ID list |
| Outputs | Error 400 |
| Priority | Must |
| Verification | Test |
| Related story | US-08 |

### FR-09.1: Processing result event

| Field | Value |
| --- | --- |
| Description | WHEN a media becomes ready or failed, the service SHALL send a result event by HTTP POST to the webhook of the media owner service. |
| Trigger | End of processing |
| Preconditions | — |
| Postconditions | The event is in the outbox for the requesting service; the owner user can read the status. |
| Inputs | Media ID, requesting service ID, status and status version |
| Outputs | Event with media ID, owner service and result |
| Priority | Must |
| Verification | Test |
| Related story | US-09 |

### FR-09.2: Get version URLs

| Field | Value |
| --- | --- |
| Description | WHEN a reader or authorized service requests a ready public media, the service SHALL return the URLs of its public versions (non-ready, failed, hidden or deleted media have none; ownership change or deletion needs owner permission). |
| Trigger | Service or user request |
| Preconditions | The media is public and ready; management operations check the owner identity. |
| Postconditions | — |
| Inputs | Media ID |
| Outputs | Version URLs |
| Priority | Must |
| Verification | Test: public URL and no access to failed, hidden and deleted media |
| Related story | US-09 |

### FR-09.3: Authenticate uploading service

| Field | Value |
| --- | --- |
| Description | IF an upload request on behalf of a user does not come from an authenticated S4, S7 or S8, THEN the service SHALL reject it (service and user IDs are recorded at creation and another service cannot reassign them). |
| Trigger | Upload request |
| Preconditions | — |
| Postconditions | — |
| Inputs | Service credentials |
| Outputs | Error 401 |
| Priority | Must |
| Verification | Test |
| Related story | US-09 |

### FR-09.4: Delete media

| Field | Value |
| --- | --- |
| Description | WHEN the authorized uploader or the link-owner service requests deletion of a ready or hidden media, the service SHALL set it to deleted. |
| Trigger | Delete request |
| Preconditions | The owner is authenticated and matched. |
| Postconditions | Versions are not public and the FR-10.1 event is recorded. |
| Inputs | Media ID |
| Outputs | Deletion confirmation |
| Priority | Should |
| Verification | Test: owner, non-owner and repeated request |
| Related story | US-09, US-10 |

### FR-10.1: Content-removed event

| Field | Value |
| --- | --- |
| Description | WHEN a review or media is hidden or deleted, the service SHALL send a content-removed event by HTTP POST to the registered webhooks of S1, S2, S4, S7 and S8. |
| Trigger | State change |
| Preconditions | — |
| Postconditions | The event is in the outbox. |
| Inputs | Unique event ID, content type and ID, target, new status, general cause, time and status version |
| Outputs | Event |
| Priority | Must |
| Verification | Test: four combinations of delete and hide of review and media, delivery to five consumers |
| Related story | US-04, US-10 |

### FR-10.2: Guaranteed event delivery

| Field | Value |
| --- | --- |
| Description | IF a webhook call does not succeed, THEN the service SHALL keep the event in a persistent outbox and send it again (at-least-once; consumers drop duplicates by event ID and older events by status version; NFR-06). |
| Trigger | Failed event sending |
| Preconditions | — |
| Postconditions | The event is kept until delivery is confirmed; duplicates are possible. |
| Inputs | Pending events |
| Outputs | — |
| Priority | Must |
| Verification | Test: unavailable webhook, duplicates and out-of-order delivery with test consumers; final check in integration testing |
| Related story | US-09, US-10 |

### FR-11.1: Organizer reputation

| Field | Value |
| --- | --- |
| Description | WHEN an authenticated S3 requests an organizer reputation and a valid program mapping exists, the service SHALL pool all public reviews of all programs of that organizer into one set and apply the DE-01 Bayesian formula once to that set (conditional on OQ-04). |
| Trigger | S3 request |
| Preconditions | S3 is authenticated and a valid mapping is available. |
| Postconditions | — |
| Inputs | Organizer ID |
| Outputs | Reputation = (C × m + sum of pooled ratings) / (C + n), with C = 5, n the number of pooled reviews and m the mean rating of all public reviews of all programs (of every organizer); count n. Empty and zero when n = 0; "not available" without mapping (review submission is not blocked) |
| Priority | Should (conditional on OQ-04) |
| Verification | Test: two programs, program without review, no mapping (after agreement) |
| Related story | US-11 |

### FR-12.1: Submit damage report

| Field | Value |
| --- | --- |
| Description | WHEN a logged-in user submits a damage report with a description, site ID and at least one ready image of their own, the service SHALL receive and validate it and run the applicable rules (conditional on OQ-02; DE-12). |
| Trigger | Report submitted |
| Preconditions | The user is logged in. |
| Postconditions | A suspicious report is pending moderation and a clean one awaits S7; permanent ownership is open. |
| Inputs | Site ID, description, image IDs |
| Outputs | Report ID |
| Priority | Should (conditional on OQ-02) |
| Verification | Test |
| Related story | US-12 |

### FR-12.2: Reject report without image

| Field | Value |
| --- | --- |
| Description | IF a damage report has no valid ready image owned by its author, THEN the service SHALL reject it (conditional on OQ-02). |
| Trigger | Report submitted |
| Preconditions | — |
| Postconditions | No report is stored. |
| Inputs | — |
| Outputs | Error |
| Priority | Should (conditional on OQ-02) |
| Verification | Test |
| Related story | US-12 |

### FR-12.3: Send damage report to S7

| Field | Value |
| --- | --- |
| Description | WHEN a report has no fraud flag or is approved by a moderator, the service SHALL send it to S7 (a rejected report is not sent; conditional on OQ-02). |
| Trigger | Rules passed or moderator approval |
| Preconditions | — |
| Postconditions | Awaiting S7; a persistent event is in the outbox. |
| Inputs | Report |
| Outputs | Webhook POST with site ID, description and image URLs |
| Priority | Should (conditional on OQ-02) |
| Verification | Test: direct path, approval path, no sending on rejection |
| Related story | US-12 |

### FR-12.4: Record S7 answer

| Field | Value |
| --- | --- |
| Description | WHEN a valid S7 answer arrives, the service SHALL move the awaiting report to accepted or rejected (conditional on OQ-02; a repeated answer has no extra effect). |
| Trigger | S7 answer |
| Preconditions | — |
| Postconditions | The author sees the status and rejection reason in their report list. |
| Inputs | S7 answer |
| Outputs | — |
| Priority | Should (conditional on OQ-02) |
| Verification | Test: accept, reject, repeated and unauthorized answer |
| Related story | US-12 |

### FR-12.5: Moderate damage report

| Field | Value |
| --- | --- |
| Description | WHEN a moderator decides on a pending damage report, the service SHALL record approval or a rejection with reason (conditional on OQ-02). |
| Trigger | Moderator decision |
| Preconditions | Moderator role; the report is pending moderation. |
| Postconditions | Approved: awaiting S7; rejected: not sent. |
| Inputs | Report ID, decision, reason |
| Outputs | Report status |
| Priority | Should (conditional) |
| Verification | Test: approve, reject, unauthorized user |
| Related story | US-07, US-12 |

### FR-13.1: Record place attribute answer

| Field | Value |
| --- | --- |
| Description | WHEN a user with a published review of a place answers yes or no to a fixed attribute, the service SHALL record the answer (conditional on OQ-01). |
| Trigger | Answer submitted |
| Preconditions | The user has a published review of the place. |
| Postconditions | The answer is stored (one per user per attribute). |
| Inputs | Place ID, attribute, value |
| Outputs | Confirmation |
| Priority | Could (conditional) |
| Verification | Test |
| Related story | US-13 |

### FR-13.2: Reject answer without review

| Field | Value |
| --- | --- |
| Description | IF the user has no published review of the place, THEN the service SHALL reject the attribute answer (conditional on OQ-01). |
| Trigger | Answer submitted |
| Preconditions | — |
| Postconditions | — |
| Inputs | — |
| Outputs | Error |
| Priority | Could (conditional) |
| Verification | Test |
| Related story | US-13 |

### FR-13.3: Confirm attribute

| Field | Value |
| --- | --- |
| Description | WHEN at least 3 distinct users answered an attribute and at least 75% of answers agree, the service SHALL mark it confirmed with that value (conditional on OQ-01). |
| Trigger | Answer recorded |
| Preconditions | — |
| Postconditions | The result is stored with value and answer count; providing it depends on FR-13.4. |
| Inputs | Answers |
| Outputs | Confirmed value |
| Priority | Could (conditional) |
| Verification | Test: 3/3, 2/3, 3/4 and 2/4; below the threshold it becomes unconfirmed |
| Related story | US-13 |

### FR-13.4: Provide confirmed attribute

| Field | Value |
| --- | --- |
| Description | WHEN an authorized consumer requests a place attribute after OQ-01 is resolved, the designated owner service SHALL return the confirmed value and answer count to S1 and Facilities & Transportation. |
| Trigger | Place attribute request |
| Preconditions | Authorized consumer; ownership decided. |
| Postconditions | No data changes. |
| Inputs | Place ID and attribute |
| Outputs | Value and count, or unconfirmed |
| Priority | Could (conditional) |
| Verification | Test after agreement: two consumers and an unconfirmed attribute |
| Related story | US-13 |

## 6. Non-functional requirements

### NFR-01: Reject invalid licenses

| Field | Value |
| --- | --- |
| Type | Security |
| Description | The service SHALL NOT store a review with a forged, expired or consumed license. |
| Fit criterion | 100 forged and 100 expired licenses are all rejected with the matching reason; of 50 concurrent requests with one valid license exactly one succeeds and 49 are rejected as consumed; only one review and one consumption are stored. |
| Verification | Test (attack scenarios) |
| Rationale | Trust in every score of the system depends on it. |
| Priority | Must |
| Related story or source | US-01 |

### NFR-02: Bulk score response time

| Field | Value |
| --- | --- |
| Type | Performance |
| Description | The service SHALL answer bulk target scores for repeated use by S2. |
| Fit criterion | With 50 concurrent requesters and 100 targets, the 95th percentile from request receipt to complete response is below 500 ms; only successful valid requests are counted, the error rate of valid requests is reported separately and no such error is accepted. |
| Verification | Test (k6 load test) |
| Rationale | S2 asks for scores several times in a row while building a plan (DE-03). |
| Priority | Must |
| Related story or source | US-08 |

### NFR-03: Review list response time

| Field | Value |
| --- | --- |
| Type | Performance |
| Description | The service SHALL return the review list of a target during page browsing. |
| Fit criterion | With 50 concurrent users, 100 public reviews per target and pages of 20, the 95th percentile of valid requests is below 1 second; the error rate is reported separately. |
| Verification | Test (k6 load test) |
| Rationale | Users open several trails in a row while comparing. |
| Priority | Should |
| Related story or source | US-05 |

### NFR-04: Image processing time

| Field | Value |
| --- | --- |
| Type | Performance |
| Description | The service SHALL make uploaded images ready quickly. |
| Fit criterion | At 20 valid 5 MB images per minute, 95% are ready within 60 seconds after confirmation (both versions, public EXIF removal and pHash done). |
| Verification | Test (load test) |
| Rationale | The user wants to attach the photo in the same session. |
| Priority | Should |
| Related story or source | US-02, US-09 |

### NFR-05: Worker outage

| Field | Value |
| --- | --- |
| Type | Resilience |
| Description | WHILE workers are down, the service SHALL keep issuing upload URLs and accepting reviews without media; confirmed media stay queued and a submission with a non-ready photo is rejected without consuming the license. |
| Fit criterion | With all workers down, valid URL and media-free submission requests succeed in under 2 seconds; pending jobs persist and are processed after recovery in arrival order under FR-02.8; no job is lost or created twice. |
| Verification | Test (workers switched off) |
| Rationale | A failing background part must not stop review submission (graceful degradation). |
| Priority | Must |
| Related story or source | US-01, US-02 |

### NFR-06: Event delivery

| Field | Value |
| --- | --- |
| Type | Reliability |
| Description | The service SHALL NOT lose events during an outage; delivery is at least once with a unique ID and status version (ignoring duplicates and old events on the consumer side needs team agreement). |
| Fit criterion | After a 10-minute outage of a consumer webhook all its pending events are delivered within 2 minutes of recovery; with injected duplicates and reordering the final state equals the latest version. |
| Verification | Test (consumer webhook switched off) |
| Rationale | Other services depend on these events to hide content. |
| Priority | Must |
| Related story or source | US-09, US-10, US-12 |

### NFR-07: Access control

| Field | Value |
| --- | --- |
| Type | Security |
| Description | The service SHALL grant access only according to the access matrix below. |
| Fit criterion | Every operation of every role has allowed and denied tests, including other owners and other services; unauthorized requests get 401 or 403; private data and previous versions are available only to authorized moderators. |
| Verification | Test and inspection of the API list |
| Rationale | Location metadata and moderation decisions are sensitive. |
| Priority | Must |
| Related story or source | US-01 to US-13; AS-03 |

### NFR-08: Capture metadata retention

| Field | Value |
| --- | --- |
| Type | Privacy |
| Description | The service SHALL keep capture time and coordinates for at most 90 days after upload (DE-04). |
| Fit criterion | A daily cleanup job runs; in a test with an advanced clock no private metadata older than 90 days remains. |
| Verification | Test and inspection of the job schedule |
| Rationale | Capture coordinates can reveal where a user lives. |
| Priority | Must |
| Related story or source | US-02 |

### NFR-09: Deleted and hidden content retention

| Field | Value |
| --- | --- |
| Type | Privacy |
| Description | The service SHALL purge data of deleted content and hidden media according to the retention table below (removal from display is immediate, physical purge is separate). |
| Fit criterion | With an advanced clock, text and previous versions of deleted reviews and originals, versions and metadata of deleted or hidden media are purged within 30 days; the 90-day limit of private metadata always holds; an open appeal blocks purging content needed for moderation but does not extend private metadata. |
| Verification | Test |
| Rationale | 30 days are enough for an appeal (14 days) and moderator review. |
| Priority | Should |
| Related story or source | US-04, US-07 |

### NFR-10: Direct upload to object storage

| Field | Value |
| --- | --- |
| Type | Constraint |
| Description | The service SHALL accept file uploads only through signed URLs directly to S3-compatible storage (MinIO). |
| Fit criterion | No service API accepts a file body and the maximum API request body is 1 MB. |
| Verification | Inspection of code and configuration |
| Rationale | Large files through the API make the service slow and vulnerable. |
| Priority | Must |
| Related story or source | Phase 2 description |

### NFR-11: Data access between services

| Field | Value |
| --- | --- |
| Type | Constraint |
| Description | The service SHALL obtain data of other services only through their API or events. |
| Fit criterion | The configuration has no database connection other than the S5 database. |
| Verification | Inspection of configuration |
| Rationale | Services share no database. |
| Priority | Must |
| Related story or source | Phase 3 instructions (service boundary) |

### NFR-12: Choice of fraud rule set

| Field | Value |
| --- | --- |
| Type | Research and development |
| Description | The service SHALL choose the active rule set by a repeatable criterion: among sets with at least 80% detection and at most 5% false positives, the highest detection, then the lowest false positive rate, then the simpler set A; if none qualifies, this is recorded and the coach decides. |
| Fit criterion | A and B run on the same 2000 clean and 400 attack reviews in four patterns; labels come from the data generation scenarios, with fixed data, seed and recorded rule version; ready images with identical pHash are available to both (B uses R5); detection and false positive rates of both and the choice or failure are reported. |
| Verification | Test: rerun the evaluation script with fixed data and seed and compare; cases where both qualify, tie or none qualifies |
| Rationale | Phase 2 research question: which rule set catches more attacks with fewer errors. |
| Priority | Must |
| Related story or source | Phase 2 research question; US-01, US-02 |

### Access matrix (NFR-07)

| Role | Access |
| --- | --- |
| Reader (even without login) | Read public reviews, target scores and URLs of ready public versions; no metadata, previous versions, queue or private moderation decisions. |
| Traveler (logged in) | Reader access; submit a review with a license; edit and delete own reviews; report reviews; upload, view status of and delete own media; appeal once on own review; submit and view own damage reports (OQ-02); answer attributes (OQ-01). |
| Moderator | Read the queue and moderation details, previous review versions and private media metadata; approve, hide and dismiss reports; moderate damage reports (conditional); record decision reasons. The role alone does not allow editing others' reviews. |
| Authenticated services (limited scope) | Read public reviews and media: S1, S2, S3, S4 (proposed); bulk scores: S1, S2; reputation: S3 (OQ-04); upload, status and deletion of own media: S4, S7, S8; damage report answer: S7 only (OQ-02); confirmed attributes: S1 and Facilities & Transportation (OQ-01). None has access to private metadata or previous versions. |
| No unauthorized role | No right to read private data, edit others' reviews, reassign others' media or make moderation decisions; requests needing authentication without credentials are rejected. |

### Proposed data retention policy (NFR-08, NFR-09, DE-13)

| Data | Retention and deletion |
| --- | --- |
| Deleted review: text, personal rating, previous versions | Removed from display at once; physically purged within 30 days. Only a non-content ID, state and jti remain to prevent reuse. |
| Hidden review | Visible only to moderators until the appeal window and handling end; text and versions purged within 30 days after the decision is final (or after author deletion). |
| Hidden or deleted media | All URLs blocked at once; original, versions, pHash and private metadata purged within 30 days. |
| Private metadata of active media | At most 90 days from upload; purged at the earlier of the 30- and 90-day limits on deletion or hiding. |
| License consumption ID and moderation decision record | Minimum non-content data needed to prevent reuse and for tracing; exact period open in OQ-08. No private information or deleted text is copied into it. |

## 7. Cross-service needs

| ID | Provider | Data or capability | When needed | Related to | Behavior when unavailable | In Phase 2 description |
| --- | --- | --- | --- | --- | --- | --- |
| N-01 | S4 | Review license after a verified hike, and the public key | At request time (before review submission), and on key rotation or expiry | US-01, FR-01.1, FR-01.10, AS-01, OQ-03 | fail-closed: without a valid key the review is rejected; a revoked key is not accepted | Yes |
| N-02 | S2 | Review license for trip stops with verified attendance, and the public key | At request time (before review submission), and on key rotation or expiry | US-01, FR-01.1, FR-01.10, AS-01, OQ-03 | fail-closed: without a valid key the review is rejected; a revoked key is not accepted | Yes |
| N-03 | S3 | Review license for program participants, and the public key | At request time (before review submission), and on key rotation or expiry | US-01, FR-01.1, FR-01.10, AS-01, OQ-03 | fail-closed: without a valid key the review is rejected; a revoked key is not accepted | Yes |
| N-04 | S3 | Program-to-organizer mapping (in the license or by API) | At request time (before review submission) | US-11, FR-11.1, OQ-04 | The review is stored; no final reputation is given until the mapping exists | New need |
| N-05 | S7 | Webhook address that receives the damage report event, and the acceptance or rejection answer | After a report passes the rules or moderator approval | US-07, US-12, FR-12.3 to FR-12.5, OQ-02 | The report stays awaiting; the persistent event is sent again without duplicate effect | Yes |
| N-06 | C1 | Confirm that a place ID exists | In the background when a target ID is first received, not during the score request | US-08, FR-08.1, FR-08.2, AS-02 | The target is reported as existence not verified, separate from a target without reviews | New need |
| N-07 | S4 | Confirm that a trail ID exists | In the background when a target ID is first received, not during the score request | US-08, FR-08.1, FR-08.2, AS-02 | The target is reported as existence not verified, separate from a target without reviews | New need |
| N-08 | S3 | Confirm that a program ID exists | In the background when a target ID is first received, not during the score request | US-08, FR-08.1, FR-08.2, AS-02 | The target is reported as existence not verified, separate from a target without reviews | New need |
| N-09 | S1 | Webhook address that receives the content-removed event and removes the content | On every hide or delete of a review or media | US-04, US-10, FR-10.1, FR-10.2, NFR-06 | The event stays in the outbox and is sent again; the consumer ignores duplicates and older versions | Yes |
| N-10 | S2 | Webhook address that receives the content-removed event and removes the content | On every hide or delete of a review or media | US-04, US-10, FR-10.1, FR-10.2, NFR-06 | The event stays in the outbox and is sent again; the consumer ignores duplicates and older versions | Yes |
| N-11 | S4 | Webhook address that receives the content-removed event and removes the content | On every hide or delete of a review or media | US-04, US-10, FR-10.1, FR-10.2, NFR-06 | The event stays in the outbox and is sent again; the consumer ignores duplicates and older versions | Yes |
| N-12 | S7 | Webhook address that receives the content-removed event and removes the content | On every hide or delete of a review or media | US-04, US-10, FR-10.1, FR-10.2, NFR-06 | The event stays in the outbox and is sent again; the consumer ignores duplicates and older versions | Yes |
| N-13 | S8 | Webhook address that receives the content-removed event and removes the content | On every hide or delete of a review or media | US-04, US-10, FR-10.1, FR-10.2, NFR-06 | The event stays in the outbox and is sent again; the consumer ignores duplicates and older versions | Yes |

User ID, moderator role and service credentials come from the shared authentication service of the core system (`AS-03`). It has no service code in the catalog, so it is not listed in the table; without it, requests that need login are rejected (fail-closed).

## 8. Traceability matrix

| Story | Source | Functional requirements | Non-functional requirements | Cross-service needs |
| --- | --- | --- | --- | --- |
| US-01 | Phase 2 (review license); Booking.com; SnappFood; User 1; User 2 | FR-01.1 to FR-01.10, FR-05.4 | NFR-01, NFR-05, NFR-12 | N-01, N-02, N-03 |
| US-02 | Phase 2 (media); Google Maps; User 1 | FR-01.6, FR-02.1 to FR-02.4, FR-02.6 to FR-02.13 | NFR-04, NFR-05, NFR-08, NFR-10, NFR-12 | — |
| US-03 | Google Maps; User 1 | FR-01.4, FR-03.1 to FR-03.4, FR-05.4 | NFR-07 | — |
| US-04 | Google Maps; Phase 2 (hiding and removal event) | FR-03.3, FR-04.1, FR-05.4, FR-10.1 | NFR-07, NFR-09 | N-09, N-10, N-11, N-12, N-13 |
| US-05 | Phase 2 (place scores); Booking.com | FR-05.1, FR-05.2, FR-05.3, FR-08.2, FR-09.2 | NFR-03 | — |
| US-06 | Google Maps; Phase 2 (moderation queue); User 1 | FR-06.1 to FR-06.3 | NFR-07 | — |
| US-07 | Phase 2 (human moderation); User 2 | FR-02.7, FR-03.2, FR-05.4, FR-07.1 to FR-07.7, FR-12.5 | NFR-07, NFR-09 | — |
| US-08 | Phase 2 (scores for S1 and S2); course example | FR-05.2, FR-08.1 to FR-08.3 | NFR-02 | N-06, N-07, N-08 |
| US-09 | Phase 2 (media agreement with S4, S7, S8) | FR-02.1 to FR-02.5, FR-02.8, FR-02.12, FR-02.13, FR-09.1 to FR-09.4, FR-10.2 | NFR-04, NFR-06, NFR-07 | — |
| US-10 | Phase 2 (hiding and removal event) | FR-04.1, FR-07.7, FR-09.4, FR-10.1, FR-10.2 | NFR-06 | N-09, N-10, N-11, N-12, N-13 |
| US-11 | Phase 2 (organizer reputation for S3) | FR-11.1 | NFR-07 | N-04 |
| US-12 | Phase 2 (damage reports to S7) | FR-10.2, FR-12.1 to FR-12.5 | NFR-06, NFR-07 | N-05 |
| US-13 | Phase 2 (place attributes); Google Maps | FR-13.1 to FR-13.4 | NFR-07 | — |

The constraints `NFR-10` and `NFR-11` come from the Phase 2 description and the Phase 3 instructions and apply to the whole service rather than to one story.

## 9. Validation

| Check | Item | Problem found | Fix |
| --- | --- | --- | --- |
| single behavior | FR-01.7 | First version: the service publishes the review and records the license as consumed. | Split into FR-01.7 (publish) and FR-01.8 (consume in the same transaction). |
| single behavior | FR-05.3 | First version: a non-public review is not shown and not counted in the score. | Counting moved to the score definition in FR-05.2; FR-05.3 only states display. |
| belongs to this service | FR-01.1 | First version: the service checks the user's presence on the trail. | Attendance verification belongs to the issuer; S5 only verifies the license, and issuing became a cross-service need. |
| completeness | FR-11.1 | Organizer reputation was offered to others but had no story or requirement. | US-11 and FR-11.1 added. |
| completeness | FR-07.4 | The transition from reported to published had no requirement. | FR-07.4 (dismiss reports) added. |
| belongs to this service | US-09, OQ-01, OQ-02 | Ownership of media links and disputed data was stated as final or unclear. | File ownership separated from the link; place attributes and damage reports moved to pending ownership. |
| completeness and verifiability | US-01 to US-13 | Some exception flows, consumers and content states had no independent test. | Acceptance criteria completed; damage report cycle, moderation and S7 answer requirements added. |
| consistency | FR-01.6, FR-02.9, FR-05.2, FR-10.2 | R5 timing, the definition of public review and duplicate event delivery were unclear. | R5 runs after the photo is ready; a reported review is public; at-least-once delivery with a duplicate and version policy. |
| verifiability | NFR-01 to NFR-12 | Some metrics, the access matrix, retention and rule selection were vague. | Fit criteria, role matrix, retention table and A/B selection rule completed. |
| realism | FR-11.1, FR-12, FR-13 | Agreements with other services are not final. | Conditional commitments marked; proposed decisions and open questions recorded. |

## 10. Assumptions, decisions and open questions

| ID | Type | Description | Related to | Follow-up |
| --- | --- | --- | --- | --- |
| AS-01 | Assumption | License issuers provide valid public keys at a fixed address; rotation, expiry and revocation are set in OQ-03. | FR-01.1, FR-01.10 | Confirm in the contract agreement with S2, S3, S4 through the coach. |
| AS-02 | Assumption | Target IDs are unique and stable in the owning services. | FR-05.1, FR-08.1 | Confirm uniqueness and the existence check with owning services before the next phase. |
| AS-03 | Assumption (confirmed) | A shared authentication service gives the same user ID and roles (including moderator) to all services; S5 defines no registration or login. | FR-03.3, FR-07.1, NFR-07 | Confirmed by the coach in the second meeting (23 Azar 1405). |
| AS-04 | Assumption (removed in 1.1) | A shared message bus is available to all services. Replaced by DE-14. | FR-09.1, FR-10.1, NFR-06 | Removed: Phase 4 rules use webhooks between services. |
| DE-01 | Decision | Score = (C × m + sum of ratings) / (C + n), with C = 5, n the number of public reviews in the scored set and m the mean rating of all public reviews of the same target type. For a target, the set is its public reviews. For an organizer, the public reviews of all their programs are pooled into one set and the formula is applied once; per-program Bayesian scores are not averaged; m is the mean over all public program reviews, not only this organizer's. | FR-05.2, FR-11.1 | Targets with one or two reviews should not rank above targets with dozens of good reviews. |
| DE-02 | Decision | The bulk score list holds at most 100 targets. | FR-08.1, FR-08.3 | A multi-day plan rarely has more than 100 places and the response stays bounded. |
| DE-03 | Decision | Performance figures assume 50 concurrent users. | NFR-02, NFR-03 | Real size of the system in the course, testable on one server. |
| DE-04 | Decision | Capture time and coordinates are kept for 90 days. | FR-02.7, NFR-08 | Enough for moderation of reports and appeals, short to limit exposure. |
| DE-05 | Decision | The report threshold is 3 distinct users. | FR-06.3 | One or two reports may be a matter of taste. |
| DE-06 | Decision | The upload URL is valid for 15 minutes and the confirmation deadline is 60 minutes. | FR-02.1, FR-02.10 | 50 MB can be uploaded on slow mobile internet in 15 minutes; 60 minutes clears abandoned files. |
| DE-07 | Decision | A valid public key is cached for at most 24 hours with a 2-second fetch timeout; expired or revoked keys are not used. | FR-01.10, OQ-03 | Accepting a review without verification would defeat the trust mechanism. |
| DE-08 | Decision | A user has one non-deleted review per target; even final hiding does not allow a new one. | FR-01.5 | Prevents repeated influence of one person on the score, as in SnappFood. |
| DE-09 | Decision | Image JPEG, PNG or WebP up to 15 MB; panorama up to 50 MB; audio MP3, M4A or OGG up to 20 MB. | FR-02.1, FR-02.2 | Covers current phone photos and S8 panoramas with manageable storage. |
| DE-10 | Decision (proposed) | R5 runs only on ready photos with a pHash before publication; submission with a non-ready photo is rejected. | US-01, US-02, FR-01.6, FR-02.9 | Team review; prevents bypassing the check. |
| DE-11 | Decision (proposed) | Three attempts for temporary errors, 30 and 60 seconds apart; permanent errors are not retried. | FR-02.8, NFR-05 | Team review; adjustable after testing. |
| DE-12 | Decision (proposed) | A damage report has no rating; only applicable rules such as duplicate text and photo (set B) are checked; R3 applies to rated reviews only. | FR-12.1, US-12, OQ-02 | Agreement with S7 and the coach. |
| DE-13 | Decision (proposed) | Physical deletion and data access follow the NFR-09 table; the appeal window and the private metadata limit are independent. | NFR-08, NFR-09 | Team and coach review; non-content data period in OQ-08. |
| DE-14 | Decision | Events are sent as HTTP POST webhooks to the address each consumer team gives in its request; the outbox keeps undelivered events. | FR-09.1, FR-10.1, FR-10.2, FR-12.3, NFR-06 | Common rules of Phase 4. |
| OQ-01 | Open question | Are place attributes owned by S5 or by Facilities & Transportation? | US-13, FR-13.1 to FR-13.4 | Coach and the Facilities & Transportation team; unanswered. |
| OQ-02 | Open question | Are damage reports owned by S5 or S7? | US-07, US-12, FR-12.1 to FR-12.5 | Coach and team S7; unanswered. |
| OQ-03 | Open question | Exact license format, signature algorithm, issuer identification and key rotation and revocation policy. | FR-01.1, FR-01.2, FR-01.10, AS-01, DE-07 | Teams S2, S3, S4; responsibility boundary clarified in the second coach meeting, format and algorithm open. The S2 draft proposes that S5 asks S2 to check and consume the permit when a review is written; this is not yet agreed. |
| OQ-04 | Open question | Does the S3 license carry the organizer ID, or is the mapping provided another way? | FR-11.1 | Team S3; unanswered. |
| OQ-05 | Open question | What panorama processing and audio format and bit rate does S8 need? Basic processing is proposed until agreed. | US-09, FR-02.4, FR-02.5 | Team S8; unanswered. The S8B draft needs the full panorama file and its angle metadata for tiling. |
| OQ-06 | Open question | Is the account creation date available from authentication? No current rule needs account data: R3 uses the first activity in S5, which S5 stores itself. | FR-01.6 | Fields needed from the account service per rule: R1 to R5 none (user ID only). If the course staff provide the creation date and the team changes R3, a cross-service need is added. |
| OQ-07 | Question (answered) | Expected number of user stories, and must all of them be implemented? | User stories and priorities | The coach confirmed that there is no fixed number of user stories. The team should define a user story for each feature it intends to implement. Additional user stories are allowed, and implementing all documented user stories is not mandatory. (Marked answered in the second coach meeting, 23 Azar 1405.) |
| OQ-08 | Open question | How long is the minimum non-content data (license consumption and moderation decision) kept? | FR-01.3, NFR-09 | Coach and team; no extra text or private metadata is kept. |
| OQ-09 | Open question | Exact consumers of public reviews and media, how target existence is checked and which webhook address each event consumer provides. | US-05, US-08, US-09, US-10, AS-02, AS-04 | Communication with license issuers clarified in the second meeting; data format details open. |

## 11. Change history

| Version | Change | Reason |
| --- | --- | --- |
| 1.0 | Baseline from the Phase 3 document | — |
| 1.1 | Webhooks instead of a message bus (US-04, US-09, US-10, US-12, FR-09.1, FR-10.1, FR-10.2, FR-12.3, NFR-06, AS-04, DE-14, N-05); page-based lists (US-05, FR-05.1, FR-07.1); event receivers added to the needs table (N-09 to N-13); OQ-06 and OQ-07 clarified; organizer reputation formula (US-11, FR-11.1, DE-01); EXIF removed from originals (US-02, FR-02.6); media attached only on submit or edit (FR-02.11, FR-03.1); background target check (N-06 to N-08); OQ-03 and OQ-05 updated | Phase 4 common rules and team review |