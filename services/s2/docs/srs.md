---
team: S2      # filled in by the course staff
doc: srs
version: "1.1"      # 1.0 is the Phase 3 document; every later change raises it (section 11)
---


# Software Requirements Specification — S2 Group Trip Planner

## 1. Introduction

### 1.1 Purpose

This document specifies the Group Trip Planner service (S2), which turns the preferences of a travel group into a shared, feasible, day-by-day and hour-by-hour itinerary and keeps it up to date during the trip. It is relied on by the S2 team (The Endgame), by the services that receive data from S2 (S4, S5 and S8) and by the course coach.

### 1.2 Service boundary

| Part | Items |
| --- | --- |
| We own | Group trip (destination, duration, members, status)<br>Member invitation (invitations, invitation and participation status)<br>Member preferences<br>Shared places list<br>Voting (deadline, quorum, results)<br>Group place score (average, least misery)<br>Itinerary (days, stops, visit order, time per stop)<br>Itinerary validation (time and place conflicts)<br>Collaborative editing (detection of incompatible edits)<br>Rescheduling (replacement plan, applied after group approval)<br>Attendance confirmation (attendance at stops, completed visits) |
| We do not own (with the owning service) | Place information and IDs: Facilities & Transportation<br>Travel time between places: Facilities & Transportation<br>Suggested places per area: S1 Atlas and Discovery<br>Event session information: S3 Events and Experiences<br>Place closure notices and travel condition alerts: S4 Trails, Conditions and Safety<br>Place ratings and reviews: S5 Reviews, Media and Trust<br>Walking and cycling routes: S6 Route Planner<br>Visiting hours and conditions of historical sites: S7 Heritage and History<br>Stops of published Stories and travelogues: S8 Stories and Virtual Tours |
| We provide to others | Planned trip information: S4<br>Attendance confirmation at stops: S5<br>Executed itinerary: S8 |

S2 owns trip information, member preferences, voting, the scheduled itinerary and attendance confirmation. It consumes place, event, rating, route and other information owned by other services, through the owner's API or events.

### 1.3 Out of scope

- W-01 Real-time editing with live synchronization: optional in Phase 2; versioned collaborative editing (US-07) remains.
- W-02 Offline mode and synchronization after reconnecting: optional in Phase 2; server-side resilience remains.
- W-03 Exact, global optimization of the whole trip: Phase 2 considers a per-day heuristic sufficient.
- W-04 Car routing and independent travel time calculation: owned by Facilities & Transportation; S2 only consumes and caches the owner's data.
- W-05 Producing the atlas, event management, safety alerts, reviews, routes, historical site data and Stories: owned by S1, S3, S4, S5, S6, S7 and S8 respectively. Integration stays in scope, including consuming S6 routes and issuing and checking single-use review permits (DE-F4, DE-F8).
- W-06 Continuous location tracking or GPS attendance confirmation: attendance is declared by the member (AS-F6).
- W-07 Booking and payment for accommodation, transportation or tickets: not in the S2 description or the stories; not developed this term.
- W-08 Behavioural profiling and recommendations from click history: Phase 2 asks only for declared preferences in aggregation.
- W-10 Notifying the creator of an attempt to accept an expired invitation: the creator sends a new invitation if needed (DE-F3).
- W-11 Withdrawal of an invitation by the creator: an invitation is only accepted, rejected or expires (DE-F7).
- W-12 Manual place search: not needed (OQ-F10).

### 1.4 Glossary

| Term | Definition | Defined by |
| --- | --- | --- |
| Group Trip | The set of information about one trip: members, preferences, places of interest and itinerary. | S2 |
| Trip Creator | The member who creates the trip and invites the others. | S2 |
| Trip Member | A person taking part in a group trip who can record preferences and take part in decisions and itinerary editing. | S2 |
| Preference | A member's declared interest in visiting a place or a proposed option. | S2 |
| Shared List | The list of places and options that members record for consideration and planning. | S2 |
| Voting | The process in which members score each place from 1 to 5; the scores are summed into a ranked leaderboard. | S2 |
| Quorum | The minimum number or proportion of votes needed for a voting result to be valid. | S2 |
| Preference Aggregation | Turning members' preferences into a score for each place, using methods such as average or least misery. | S2 |
| Itinerary | The scheduled trip plan showing the order and time of place visits and events over the days. | S2 |
| Stop | A specific place or event that has a time allocated in the itinerary. | S2 |
| Travel Time | The time needed to move between two places. | Facilities & Transportation |
| Rescheduling | Producing a replacement plan when conditions change or the current plan becomes inconsistent. | S2 |
| Executed Itinerary | The plan the group actually carried out, with the stops whose attendance was confirmed. | S2 |

### 1.5 References

- Phase 2 service description of S2.
- CS-01 Wanderlog: https://wanderlog.com/
- CS-02 TripIt: https://www.tripit.com/web
- Interviews with User 1 (trip coordinator) and User 2 (travel companion).

## 2. Overall description

### 2.1 Background and need

Planning a group trip, especially a multi-day one, requires coordinating members, collecting their interests and preferences, choosing places and scheduling visits. Members may disagree about places, or a proposed plan may not fit real constraints such as opening hours, travel time and event times. S2, one service of the comprehensive Iran discovery and travel system, supports joint planning and turns group preferences into a coherent, feasible plan.

Members create a trip, invite each other, record interests and places in a shared list and score the places in a vote. S2 then proposes a day-by-day, hour-by-hour plan that members edit together. During the trip it must also react to changes, such as a place closing or an event being rescheduled, by replanning. Its main users are people travelling as a group who want one shared, realistic plan without scattered coordination.

### 2.2 Problem domain

| Role | Description |
| --- | --- |
| Trip creator | A group member who creates the trip and invites the other travellers. |
| Trip member | A person invited to or joined in the trip who can record interests, vote and take part in editing the itinerary. |
| S1 Atlas and Discovery | Gives S2 the suggested places of each area. |
| S3 Events and Experiences | Provides event session information for the itinerary. |
| S4 Trails, Conditions and Safety | Receives trip information and sends closure notices and travel condition alerts to S2. |
| S5 Reviews, Media and Trust | Provides place ratings and enables reviews for stops with confirmed attendance. |
| S6 Route Planner | Provides walking and cycling routes. |
| S7 Heritage and History | Provides visiting hours and conditions of historical sites. |
| S8 Stories and Virtual Tours | Provides Story stops and receives the executed itinerary to build travelogues. |
| Facilities & Transportation | Provides place information and travel times between places. |

**Main data and processes**

- Creating and managing group trips and inviting travellers.
- Recording members' interests and preferences and building a shared list of places.
- Voting by scoring each place from 1 to 5, with a deadline and a quorum.
- Aggregating preferences into a group score per place (for example average or least misery).
- Generating a day-by-day, hour-by-hour itinerary with a per-day heuristic algorithm.
- Validating the itinerary to prevent time conflicts.
- Collaborative editing with detection of incompatible changes, so that no member's change is removed unintentionally.
- Rescheduling when conditions change, replacing the previous plan after group approval.
- Recording attendance at stops and confirming completed visits.

### 2.3 Operational scenario

**Planning and carrying out a multi-day group trip.** Five people want a three-day trip to Kashan. Some are interested in historical sites; others prefer nature and local experiences. They also want to attend some local events held during the trip. One of them decides to use S2 to coordinate the plan.

1. **Create and invite.** One person creates a trip with destination Kashan, a duration of three days and a date. As trip creator, this person alone may change the core information (destination, start date, duration). The creator then invites the others.
2. **Interests and places.** Each member records interests and places to visit. S2 gets the area's suggested places from S1. Members add places to the shared list, and place information comes from Facilities & Transportation.
3. **Voting.** Once the shared list is complete, each member gives each place a score from 1 to 5. The scores of each place are summed and shown as a ranked leaderboard, and places are chosen on the collective preference.
4. **Data from other services.** S2 gets place information and travel times from Facilities & Transportation, event sessions on the trip days from S3, place ratings from S5, historical site hours and conditions from S7 and, if needed, walking and cycling routes from S6.
5. **Generate and validate.** Using the aggregated preferences and this data, S2 proposes a three-day plan with a per-day heuristic. For example, a museum visit is scheduled before closing time, and travel times and fixed event times are respected. The service's validator checks that no time conflict remains.
6. **Review and edit.** All members see the plan, comment on the order and timing and submit changes. Each change is checked against the latest version. If it does not conflict, a new version is created and shown to everyone. If two members started from the same version and changed the same stop, the second change is not saved and both changes are shown to the member whose change was rejected, to choose. No change is overwritten without members knowing.
7. **Changes in conditions.** If S4 publishes a closure notice for a place in the plan, S2 receives it and informs the members, who can propose a replacement or adjust the other visits. The replacement plan replaces the previous one if a majority (more than half of the members) approves it; if a majority rejects it, the previous plan is kept unchanged.
8. **Trip and attendance.** On reaching each stop, members record their attendance, so S2 knows which visits happened. Attendance confirmation goes to S5 so that members can review places they really visited.
9. **End of trip.** S2 gives the executed itinerary and confirmed stops to S8 to build a travelogue. Later, on a user's request, S2 can also take the stops of a published S8 Story into a new trip.

**Result.** The group has a shared, scheduled plan based on members' preferences and real constraints, which can be revised when conditions change, and the information about the actual trip is available to related services.

### 2.4 Requirement sources

| Source | Type | Summary | Needs found |
| --- | --- | --- | --- |
| Phase 2 description | Service description | Multi-day trip, invitations, preferences, shared list; voting with deadline and quorum; aggregation with at least two methods; heuristic daily and hourly planning with an independent validator; collaborative editing; rescheduling; attendance; exchange with other services. R&D question: compare the heuristic with a simpler method such as greedy on sample trips by feasible visits, wasted time and the least satisfied member's satisfaction. Optional: plain-language explanation with a ready-made language model, real-time editing, offline mode. Initial data: travel time matrix of places in a few sample areas from Facilities & Transportation. | The capabilities listed in the summary; R&D comparison; optional features. |
| CS-01 Wanderlog | Case study | For individuals, families and friends planning multi-day trips: daily plan, invitation by link or email, collaborative editing, places with opening hours, route optimization. Reported problem: slowness as stops increase (a long group trip also reported slowness and disruption, cause not certain). | Shared list and plan, member participation, travel time display; avoid slowness with many stops. |
| CS-02 TripIt | Case study | For leisure and business travellers: consolidates booking information, adds and edits activities, shares plans with view or edit permission. Reported problems: occasionally jumbled entered data; an edit-sharing option reported as unavailable although the official guide describes it. | Shared plan, separate view and edit access, plan correction; avoid accepting inconsistent data and unclear edit permission. |
| User 1 | Interview (trip coordinator, two-day trip of four friends to the north) | Suggestions scattered across private and group messages, one place written under two names, differing tastes (forest or beach), traffic and queues broke the plan, sudden bad weather forced a change. | Shared suggestion list, no duplicate places, preference aggregation with attention to satisfaction, voting with deadline, opening status, travel time and if available traffic and weather, rest time, replanning with group approval, access to the latest version. |
| User 2 | Interview (travel companion, four-day family trip to Isfahan, eight people) | One person wrote the plan, elders' opinions dominated, some suggestions were dropped, the plan was too tight, changes were made without asking everyone. | Recording preferences, member satisfaction, a feasible validated plan, collaborative editing, group approval of replacements, attendance recording. |

## 3. User stories

### US-01: Create a group trip

| Field | Value |
| --- | --- |
| Actor | Trip creator (a group member who wants to plan a multi-day trip) |
| Goal | As a trip creator, I want to create a trip with a destination and duration so that joint planning starts from a single place. |
| Priority | Must |
| Dependencies | No other service |
| Source | User 1; CS-01; Phase 2 description |

**Main flow**

1. The creator enters the destination and number of days.
2. The service creates the trip with status "In planning" and registers the creator as a member.
3. The service shows the trip ID and summary.

**Exception flows**

- 1a. If the destination is empty or the duration is outside 1–14 days, the service does not create the trip and shows the reason.

**Acceptance criteria**

1. Given a signed-in creator, when they enter destination "Kashan" and duration 3 days, then a trip with status "In planning" and one member (the creator) is created.
2. Given a signed-in creator, when they enter a duration of 0 or 20 days, then no trip is created and an invalid-duration error is shown (flow 1a).

### US-02: Invite travellers to the trip

| Field | Value |
| --- | --- |
| Actor | Trip creator |
| Goal | As a trip creator, I want to invite travellers so that all members can take part in planning. |
| Priority | Must |
| Dependencies | US-01 |
| Source | User 1; CS-01 (invitation by link or email) |

**Main flow**

1. The creator enters the traveller's ID or email.
2. The service creates an invitation with status "Pending" and sends it.
3. The traveller accepts and becomes a trip member.

**Exception flows**

- 2a. If the traveller is already a member or has an active invitation, the service does not create a duplicate.
- 3a. If the invitation has expired, the service rejects the acceptance and the creator can send a new one.
- 3b. If the traveller rejects the invitation, the service marks it "Rejected" and does not add the traveller to the trip.

**Acceptance criteria**

1. Given an existing trip, when the creator invites a new traveller and they accept, then the traveller appears in the member list.
2. Given a traveller who is a member, when invited again, then no invitation is created and "Already a member" is shown (flow 2a).
3. Given 7 days have passed since the invitation was sent, when the traveller accepts, then acceptance is rejected and the invitation status is "Expired" (flow 3a).
4. Given a pending invitation, when the traveller rejects it, then its status is "Rejected" and the traveller is not a member (flow 3b).

### US-03: Add a favourite place to the shared list

| Field | Value |
| --- | --- |
| Actor | Trip member |
| Goal | As a trip member, I want to record a favourite place with my interest level in the shared list so that everyone's suggestions are collected in one place and not lost. |
| Priority | Must |
| Dependencies | US-01; S1; Facilities & Transportation (place information) |
| Source | User 1 (suggestions got lost among messages); CS-01 |

**Main flow**

1. The member picks a place from the area suggestions (S1).
2. The member enters an interest level from 1 to 5.
3. The service records the place with its information (Facilities & Transportation) in the shared list and shows it to all members.

**Exception flows**

- 1a. If S1 does not respond, the service informs the member that suggestions are unavailable (graceful degradation).
- 3a. If the place is already in the list, the service creates no duplicate and records the member's interest on the same place.
- 3b. If Facilities & Transportation does not respond, the service does not record the place and shows an error (fail-closed).

**Acceptance criteria**

1. Given a trip member, when they record a place with interest 4, then the place with their name and interest is visible in every member's list.
2. Given S1 is unavailable, when a member asks for area suggestions, then a message that suggestions are unavailable is shown (flow 1a).
3. Given a place already in the list, when another member adds it, then the list shows one place with two interests (flow 3a).
4. Given Facilities & Transportation does not respond, when a member records a place, then it is not recorded and an error is shown (flow 3b).

### US-04: Vote with a deadline and quorum

| Field | Value |
| --- | --- |
| Actor | Trip member (voter); the trip creator opens the vote |
| Goal | As a trip member, I want to score the places in a vote with a set deadline so that the group reaches a decision without scattered follow-ups. |
| Priority | Must |
| Dependencies | US-02; US-03 |
| Source | User 1 (members answered late); CS-01; Phase 2 description |

**Main flow**

1. The creator opens a vote on the places in the shared list and sets the deadline and quorum.
2. The service shows the vote to all members.
3. Each member gives every place a score from 1 to 5 and submits the scores.
4. At the deadline the service closes the vote, sums the scores of each place and shows the places as a ranked leaderboard.

**Exception flows**

- 1a. If the deadline is in the past or the quorum exceeds the number of members, the vote is not created.
- 3a. If the member has already voted, a second submission is not accepted.
- 3b. If a place has no score or a score outside 1–5, the submission is not accepted.
- 4a. If the quorum is not reached at the deadline, the result is declared "Invalid" and the creator can extend the deadline.

**Acceptance criteria**

1. Given a trip with 5 members and quorum 3, when 3 members score every place and the deadline passes, then a "Valid" leaderboard with each place's total score is shown.
2. Given 2 submissions and quorum 3, when the deadline passes, then the status is "Invalid" and no leaderboard winner is announced (flow 4a).
3. Given a member has voted, when they submit again, then the second submission is not recorded and "You have already voted" is shown (flow 3a).
4. Given a creator enters a past deadline, when creating the vote, then it is not created and a deadline error is shown (flow 1a).
5. Given a member leaves a place unscored or enters 6, when they submit, then nothing is recorded and an error is shown (flow 3b).

### US-05: Aggregate preferences with two methods and compare satisfaction

| Field | Value |
| --- | --- |
| Actor | Trip creator |
| Goal | As a trip creator, I want to aggregate members' preferences with the average and least misery methods and compare member satisfaction so that I choose places that even the least satisfied member is not unhappy with. |
| Priority | Must |
| Dependencies | US-03; US-04 |
| Source | User 2 (member satisfaction); Phase 2 description (R&D question) |

**Main flow**

1. The creator requests preference aggregation.
2. The service computes each place's group score with both methods.
3. The service shows, side by side for each method, the average satisfaction and the least satisfied member's satisfaction.
4. The creator picks one method for building the plan.

**Exception flows**

- 2a. If a member has recorded no preference, the service leaves them out of the calculation and lists the members without preferences.

**Acceptance criteria**

1. Given 4 members have recorded interests, when aggregation is requested, then each place's score under both methods and the least satisfied member's satisfaction per method are shown.
2. Given one of 5 members has no preference, when aggregation runs, then it uses 4 members and shows the name of the member without preferences (flow 2a).

### US-06: Generate and validate a daily and hourly itinerary

| Field | Value |
| --- | --- |
| Actor | Trip creator |
| Goal | As a trip creator, I want a day-by-day, hour-by-hour plan that respects opening hours, travel times and fixed-time events so that it is feasible in practice. |
| Priority | Must |
| Dependencies | US-05; Facilities & Transportation; S3; S7 |
| Source | User 1 (distance and closed places); User 2 (tight plan); CS-01 |

**Main flow**

1. The creator requests plan generation.
2. The service gets opening hours and travel times (Facilities & Transportation), event sessions (S3) and site visiting conditions (S7).
3. The service arranges the order and time of each day's stops with a heuristic algorithm.
4. The validator checks the plan and, if there is no conflict, the service shows it.

**Exception flows**

- 2a. If travel time data is unavailable, the service does not build the plan and states the reason (fail-closed).
- 2b. If S3 or S7 does not respond, the service builds the plan without that data and marks the affected stops.
- 4a. If not all places fit, the service lists the places left out.

**Acceptance criteria**

1. Given 8 places with known opening hours, when a 3-day plan is generated, then every stop is within its opening hours and consecutive stops are separated by at least the travel time.
2. Given an event on day two at 18:00, when the plan is generated, then the event is at exactly that time and no stop overlaps it.
3. Given travel time data is unavailable, when a plan is requested, then none is built and an error is shown (flow 2a).
4. Given S3 does not respond, when a plan is generated, then it is built without events and a message is shown (flow 2b).
5. Given more places than one day can hold, when the plan is generated, then the left-out places are listed (flow 4a).

### US-07: Edit the itinerary together and detect conflicts

| Field | Value |
| --- | --- |
| Actor | Trip member |
| Goal | As a trip member, I want to edit the plan and be told about an incompatible simultaneous edit by another member so that nobody's change is removed unnoticed. |
| Priority | Should |
| Dependencies | US-06 |
| Source | User 2 (changing the plan myself); CS-02 (separate editing access, inconsistent data) |

**Main flow**

1. The member moves or removes a stop.
2. The service compares the change with the current plan version.
3. If there is no conflict, the service saves the change and shows it to everyone.

**Exception flows**

- 2a. If another member changed the same stop after this member's base version, the service does not save the change and shows both changes to choose from.
- 3a. If the change causes a time conflict, the service rejects it and shows the conflict.

**Acceptance criteria**

1. Given a member with the current version, when they move a stop without conflict, then the change is saved and visible in every member's plan.
2. Given two members started from the same version and changed the same stop, when the second submits, then the change is not saved and the conflict is reported with both changes (flow 2a).
3. Given a move that overlaps another stop, when the member submits it, then it is rejected and the conflict is shown (flow 3a).

### US-08: Reschedule after a place closes

| Field | Value |
| --- | --- |
| Actor | Trip creator; S4 sends the closure notice |
| Goal | As a trip creator, I want to receive a replacement plan after a place is announced closed, replacing the previous one only with group approval, so that the trip continues and nobody follows an old version. |
| Priority | Should |
| Dependencies | US-06; S4 |
| Source | User 1 (previous version); User 2 (asking everyone's opinion); Phase 2 description |

**Main flow**

1. S4 announces the closure of a place in a planned trip.
2. The service marks the affected stop and proposes a replacement for the rest of that day.
3. Members review the replacement and vote to approve it.
4. With group approval, the replacement becomes the plan.

**Exception flows**

- 1a. If the notice concerns a place not in the plan, the service ignores it.
- 2a. If no replacement can be built for the affected stop, the service informs the creator.
- 3a. If the group rejects the replacement, the previous plan (with the closure mark) remains.

**Acceptance criteria**

1. Given a planned trip whose information S4 can access, when S4 announces the closure of a stop, then the stop is marked and a replacement plan is proposed.
2. Given a proposed replacement, when a majority approves it, then it replaces the previous plan and all members see the new version.
3. Given a proposed replacement, when the group rejects it, then the previous plan is unchanged (flow 3a).
4. Given the closed place is not in the plan, when S4 sends the notice, then the plan does not change (flow 1a).

### US-09: Record attendance at a stop

| Field | Value |
| --- | --- |
| Actor | Trip member |
| Goal | As a trip member, I want to record my attendance at each stop so that completed visits are known and I can review the place. |
| Priority | Should |
| Dependencies | US-06; S5; S8 |
| Source | User 2 (know which visits were done); Phase 2 description |

**Main flow**

1. The member records attendance at a plan stop.
2. The service saves the attendance for that stop and member.
3. The service makes the attendance confirmation available to S5 so that a review is possible.
4. After the trip ends, the service makes the executed itinerary available to S8.

**Exception flows**

- 1a. If the stop is not in the plan, the service does not record attendance.
- 2a. If the member already recorded attendance for this stop, no duplicate is created.
- 3a. If S5 is unavailable, the service saves the attendance and retries sending the confirmation later.

**Acceptance criteria**

1. Given a stop in the plan, when a member records attendance, then it appears on that stop with its time and the confirmation is retrievable by S5.
2. Given recorded attendance, when the member records it again, then no second record is created (flow 2a).
3. Given a stop ID not in the plan, when a member records attendance, then it is rejected and an error is shown (flow 1a).
4. Given S5 does not respond, when a member records attendance, then it is saved and the confirmation stays in the retry queue (flow 3a).
5. Given the trip has ended and attendance is recorded, when S8 asks for the executed itinerary, then the list of confirmed stops is returned.

### US-10: Add the stops of an S8 Story to the itinerary

| Field | Value |
| --- | --- |
| Actor | Trip creator |
| Goal | As a trip creator, I want to add the stops of a published S8 Story to my trip plan so that the group gets its suggested route without entering each place by hand. |
| Priority | Should |
| Dependencies | US-03; US-06; S8 |
| Source | Phase 2 description (turning S8 Story stops into a plan on user request) |

**Main flow**

1. The creator picks a published S8 Story and asks to add its stops to the trip.
2. The service gets the Story's stop list from S8.
3. The service adds the stops to the shared list as suggested places.
4. The creator reviews the added stops and the plan is updated by running generation and validation again (US-06).

**Exception flows**

- 1a. If the Story is unpublished or does not exist in S8, the service adds nothing and shows the reason.
- 2a. If S8 does not respond, the service reports the request as not done and the trip is unchanged.
- 3a. If a stop is already in the shared list, the service does not add it again.
- 4a. If a stop does not fit in the plan, the service shows it among the left-out places (flow 4a of US-06).

**Acceptance criteria**

1. Given a published Story with 5 stops, when the creator adds it, then 5 stops appear in the shared list.
2. Given the stops have been added, when the plan is regenerated, then they respect opening hours and travel times like other places.
3. Given an unpublished or missing Story, when adding is requested, then no stop is added and an error is shown (flow 1a).
4. Given S8 does not respond, when adding is requested, then the trip is unchanged and a message is shown (flow 2a).
5. Given a Story stop already in the list, when the Story is added, then no duplicate is created (flow 3a).



## 4. State model

Main entity: Group Trip

Four supporting entities (invitation, vote, itinerary, replacement proposal) also have states. "Not created", "Not built" and "Rejected" are failure states. Trip cancellation appears in no story and is recorded in OQ-F8.

### Group trip

| Current state | Trigger | Next state | Requirement |
| --- | --- | --- | --- |
| Start | The creator submits a non-empty destination, a valid start date and a duration of 1–14 days | In planning | FR-01.1, FR-01.2 |
| Start | The creator submits an empty destination, an invalid start date or an invalid duration | Not created (rejected) | FR-01.4 |
| In planning | The creator finalizes the current plan version | Planned | FR-07.9 |
| Planned | The first member attendance is recorded | In progress | FR-09.6 |
| Planned | The creator declares the end of the trip | Ended | FR-09.7 |
| In progress | The creator declares the end of the trip | Ended | FR-09.7 |

### Invitation

| Current state | Trigger | Next state | Requirement |
| --- | --- | --- | --- |
| Start | The creator invites a new traveller | Pending | FR-02.1, FR-02.2 |
| Start | The traveller is a member or has an active invitation | Not created | FR-02.4 |
| Pending | The traveller accepts within the time limit | Accepted | FR-02.3 |
| Pending | 7 days pass since sending | Expired | FR-02.5 |
| Pending | The traveller rejects the invitation | Rejected | FR-02.9 |
| Expired | The traveller opens the invitation link to accept | Expired | FR-02.6 |

### Vote

| Current state | Trigger | Next state | Requirement |
| --- | --- | --- | --- |
| Start | The creator enters a future deadline and a valid quorum | Open | FR-04.1, FR-04.3 |
| Start | The deadline is invalid (past, or later than one day before trip start) or the quorum is invalid | Not created (rejected) | FR-04.2 |
| Open | A member submits scores for the first time | Open | FR-04.4 |
| Open | A member submits incomplete or out-of-range scores (rejected) | Open | FR-04.13 |
| Open | A member who has voted tries to vote again (rejected) | Open | FR-04.5 |
| Open | Deadline passes, voters ≥ quorum and one place has the highest total | Closed (valid) | FR-04.6, FR-04.7 |
| Open | Deadline passes and voters < quorum | Invalid | FR-04.8 |
| Invalid | The creator extends the deadline | Open | FR-04.9 |
| Closed (valid) / Invalid | A member votes | Unchanged | FR-04.10 |
| Open | Deadline passes, voters ≥ quorum and the top totals are tied | Awaiting creator decision | FR-04.11 |
| Awaiting creator decision | The creator picks one of the tied places | Closed (valid) | FR-04.12 |

### Itinerary

| Current state | Trigger | Next state | Requirement |
| --- | --- | --- | --- |
| Start | Generation with sufficient data and conflict-free validation | Active (version 1) | FR-06.2, FR-06.6, FR-06.7 |
| Start | Travel time is unavailable | Not generated (failed) | FR-06.9 |
| Start | The validator finds a conflict | Rejected (draft with conflict) | FR-06.8, FR-06.15 |
| Active (version n) | A member change without conflict or overlap | Active (version n+1) | FR-07.3 |
| Active | A conflicting or overlapping change | Active | FR-07.5, FR-07.8 |
| Active | A conflict is resolved by the member's choice | Active (version n+1) | FR-07.7 |
| Active (version n) | An approved replacement is applied | Replaced; new version active | FR-08.7, FR-08.8 |

### Replacement proposal

| Current state | Trigger | Next state | Requirement |
| --- | --- | --- | --- |
| Start | The closed stop is marked and a valid replacement is built | Awaiting group approval | FR-08.3, FR-08.4, FR-08.5 |
| Start | No replacement can be built | Not built | FR-08.10 |
| Awaiting group approval | At the deadline, a majority of voters approves | Approved (applied) | FR-08.6, FR-08.7 |
| Awaiting group approval | At the deadline, a majority of voters rejects, or nobody has voted | Rejected | FR-08.9 |
| Awaiting group approval | Approve and reject votes are tied and the creator decides | Approved or rejected, per the creator | FR-08.12 |

## 5. Functional requirements

### FR-01.1: Create a trip

| Field | Value |
| --- | --- |
| Description | WHEN the creator submits a non-empty destination, a valid start date and a duration of 1 to 14 days, the service SHALL create a trip with status "In planning". |
| Trigger | Trip creation request |
| Preconditions | The user is signed in. |
| Postconditions | The trip is stored with a unique ID, start date and status "In planning". |
| Inputs | Destination, start date, number of days |
| Outputs | Trip ID |
| Priority | Must |
| Verification | Test: submit "Kashan", a future start date and 3 days; check the stored trip has status "In planning". |
| Related story | US-01 |

### FR-01.2: Register the creator as a member

| Field | Value |
| --- | --- |
| Description | WHEN a trip is created, the service SHALL add the creator to the member list with the role "Creator". |
| Trigger | Trip created |
| Preconditions | The trip has been created. |
| Postconditions | The member list has exactly one member, with role "Creator". |
| Inputs | User ID |
| Outputs | Recorded role |
| Priority | Must |
| Verification | Test: after creation, the member list holds only the creator with role "Creator". |
| Related story | US-01 |

### FR-01.3: Show trip ID and summary

| Field | Value |
| --- | --- |
| Description | WHEN a trip is created, the service SHALL show the trip ID and summary (destination, duration, status, number of members). |
| Trigger | Trip created |
| Preconditions | The trip has been created. |
| Postconditions | No data changes. |
| Inputs | Trip ID |
| Outputs | Trip ID and summary |
| Priority | Must |
| Verification | Test: after creation, the ID and summary are shown. |
| Related story | US-01 |

### FR-01.4: Reject an invalid trip

| Field | Value |
| --- | --- |
| Description | IF the destination is empty, the start date is empty or in the past, or the duration is outside 1 to 14 days, THEN the service SHALL reject the request with a message giving the reason. |
| Trigger | Trip creation request |
| Preconditions | The user is signed in. |
| Postconditions | No trip is created. |
| Inputs | Destination, start date, number of days |
| Outputs | Error message (invalid destination, start date or duration) |
| Priority | Must |
| Verification | Test: durations 0 and 20, an empty destination and yesterday's date; check rejection and reason. |
| Related story | US-01 |

### FR-02.1: Create an invitation

| Field | Value |
| --- | --- |
| Description | WHEN the creator enters a traveller's ID or email, the service SHALL create an invitation with status "Pending". |
| Trigger | Traveller ID or email submitted |
| Preconditions | The user is signed in and is the trip creator. The traveller is neither a member nor has a pending invitation. |
| Postconditions | The invitation is stored with its sending time and status "Pending". |
| Inputs | Traveller ID or email |
| Outputs | Invitation ID |
| Priority | Must |
| Verification | Test: invite a new email; check status "Pending". |
| Related story | US-02 |

### FR-02.2: Send the invitation

| Field | Value |
| --- | --- |
| Description | WHEN an invitation is created, the service SHALL send it to the traveller. |
| Trigger | Invitation created |
| Preconditions | The invitation is "Pending". |
| Postconditions | The invitation has been sent to the traveller. |
| Inputs | Invitation |
| Outputs | Invitation link or notification |
| Priority | Must |
| Verification | Test: the invitation reaches a test traveller. |
| Related story | US-02 |

### FR-02.3: Accept an invitation

| Field | Value |
| --- | --- |
| Description | WHEN a traveller accepts a "Pending" invitation, the service SHALL register them as a trip member. |
| Trigger | Invitation accepted |
| Preconditions | The invitation is "Pending" and less than 7 days have passed since it was sent. |
| Postconditions | The invitation is "Accepted" and the traveller is a member. |
| Inputs | Invitation ID |
| Outputs | Member in the member list |
| Priority | Must |
| Verification | Test: accept on day three; the traveller appears in the member list. |
| Related story | US-02 |

### FR-02.4: Prevent duplicate invitations

| Field | Value |
| --- | --- |
| Description | IF the traveller is a trip member or has a "Pending" invitation, THEN the service SHALL NOT create a new invitation (an expired invitation does not count as active). |
| Trigger | Traveller ID or email submitted |
| Preconditions | The user is signed in and is the trip creator. |
| Postconditions | No new invitation is created. |
| Inputs | Traveller ID or email |
| Outputs | "Already a member" or "Has an active invitation" message |
| Priority | Must |
| Verification | Test: invite a current member again; no invitation is created and the message is shown. |
| Related story | US-02 |

### FR-02.5: Expire an invitation

| Field | Value |
| --- | --- |
| Description | WHEN 7 days have passed since a "Pending" invitation was sent, the service SHALL set its status to "Expired". |
| Trigger | 7 days elapsed since sending |
| Preconditions | The invitation is "Pending". |
| Postconditions | The invitation is "Expired". |
| Inputs | Sending time |
| Outputs | — |
| Priority | Must |
| Verification | Test: with a simulated clock advance 7 days; status is "Expired". |
| Related story | US-02 |

### FR-02.6: Reject acceptance of an expired invitation

| Field | Value |
| --- | --- |
| Description | IF a traveller accepts an expired invitation, THEN the service SHALL reject the acceptance. |
| Trigger | Attempt to accept |
| Preconditions | The invitation is "Expired". |
| Postconditions | The traveller does not become a member; the creator can send a new invitation. |
| Inputs | Invitation ID |
| Outputs | Expiry message |
| Priority | Must |
| Verification | Test: accept an expired invitation; rejected and no membership. |
| Related story | US-02 |

### FR-02.7: REMOVED: notify about an expired invitation

| Field | Value |
| --- | --- |
| Description | Removed by decision DE-F3: no notification is sent to the creator about an attempt to accept an expired invitation. The ID is kept for earlier references. |
| Trigger | — |
| Preconditions | — |
| Postconditions | — |
| Inputs | — |
| Outputs | — |
| Priority | Removed |
| Verification | — |
| Related story | US-02 |

### FR-02.8: Show the member list

| Field | Value |
| --- | --- |
| Description | WHEN a member requests the member list, the service SHALL show the trip's member list. |
| Trigger | Member list request |
| Preconditions | The user is signed in and is a trip member. |
| Postconditions | No data changes. |
| Inputs | Trip ID |
| Outputs | Member list with roles |
| Priority | Must |
| Verification | Test: a trip with 3 members shows 3 rows with roles. |
| Related story | US-02 |

### FR-02.9: Reject an invitation

| Field | Value |
| --- | --- |
| Description | WHEN a traveller rejects a "Pending" invitation, the service SHALL set its status to "Rejected". |
| Trigger | Invitation rejected |
| Preconditions | The invitation is "Pending" and less than 7 days have passed since it was sent. |
| Postconditions | The invitation is "Rejected" and the traveller is not a member. |
| Inputs | Invitation ID |
| Outputs | Rejection confirmation |
| Priority | Must |
| Verification | Test: reject a pending invitation; status "Rejected" and no membership. |
| Related story | US-02 |

### FR-03.1: Show area suggestions

| Field | Value |
| --- | --- |
| Description | WHEN a member requests area suggestions, the service SHALL get the destination's suggested places from S1 and show them. |
| Trigger | Suggestions request |
| Preconditions | The user is signed in and is a trip member. S1 is available. |
| Postconditions | No data changes. |
| Inputs | Trip destination |
| Outputs | List of suggested places |
| Priority | Must |
| Verification | Test: request suggestions for "Kashan"; compare with S1's response. |
| Related story | US-03 |

### FR-03.2: Report unavailable suggestions

| Field | Value |
| --- | --- |
| Description | IF S1 does not respond, THEN the service SHALL show a message that suggestions are unavailable (graceful degradation). |
| Trigger | Suggestions request |
| Preconditions | The user is signed in and is a trip member. |
| Postconditions | Other trip features keep working unchanged. |
| Inputs | Trip destination |
| Outputs | Unavailability message |
| Priority | Must |
| Verification | Test: switch S1 off; check the message. |
| Related story | US-03 |

### FR-03.3: REMOVED: search places manually

| Field | Value |
| --- | --- |
| Description | Removed: manual place search is not needed (answer to OQ-F10). The ID is kept for earlier references. |
| Trigger | — |
| Preconditions | — |
| Postconditions | — |
| Inputs | — |
| Outputs | — |
| Priority | Removed |
| Verification | — |
| Related story | US-03 |

### FR-03.4: Record a place with interest

| Field | Value |
| --- | --- |
| Description | WHEN a member records a place and an interest level (1 to 5), the service SHALL record the place with that interest in the shared list. |
| Trigger | Place and interest submitted |
| Preconditions | The user is signed in and is a trip member. The place is not in the list; its information is received from Facilities & Transportation. |
| Postconditions | The place, its information and the member's interest are stored in the shared list. |
| Inputs | Place ID, interest (1–5) |
| Outputs | Recorded place |
| Priority | Must |
| Verification | Test: record a place with interest 4; check name and interest in the list. |
| Related story | US-03 |

### FR-03.5: Show the shared list

| Field | Value |
| --- | --- |
| Description | WHEN a member requests the shared list, the service SHALL show the places with each member's name and interest, identically to all members. |
| Trigger | Shared list request |
| Preconditions | The user is signed in and is a trip member. |
| Postconditions | No data changes. |
| Inputs | Trip ID |
| Outputs | Shared list with interests |
| Priority | Must |
| Verification | Test: two members read the list; the content is identical. |
| Related story | US-03 |

### FR-03.6: Record interest on a duplicate place

| Field | Value |
| --- | --- |
| Description | IF the place is already in the list, THEN the service SHALL record the member's interest on that place without creating a duplicate place. |
| Trigger | Existing place submitted |
| Preconditions | The user is signed in and is a trip member. The place is in the list. |
| Postconditions | The list has one place with several interests. |
| Inputs | Place ID, interest |
| Outputs | Updated list |
| Priority | Must |
| Verification | Test: a second member records the same place; one place with two interests. |
| Related story | US-03 |

### FR-03.7: Edit a recorded interest

| Field | Value |
| --- | --- |
| Description | WHEN a member changes their recorded interest, the service SHALL replace the previous value with the new one. |
| Trigger | Interest change |
| Preconditions | The user is signed in and is a trip member. The member has recorded an interest and the trip start date has not arrived (DE-F5). |
| Postconditions | The new interest is stored. |
| Inputs | Place ID, interest (1–5) |
| Outputs | Updated interest |
| Priority | Should |
| Verification | Test: change 2 to 5 before the start date (replaced); on or after the start date (rejected). |
| Related story | US-03 |

### FR-03.8: Reject a place when Facilities & Transportation fails

| Field | Value |
| --- | --- |
| Description | IF Facilities & Transportation does not respond, THEN the service SHALL reject recording the place with an error message (fail-closed). |
| Trigger | Place submission |
| Preconditions | The user is signed in and is a trip member. |
| Postconditions | The place is not recorded. |
| Inputs | Place ID |
| Outputs | Error message |
| Priority | Must |
| Verification | Test: switch Facilities & Transportation off; nothing is recorded and an error is shown. |
| Related story | US-03 |

### FR-03.9: Reject out-of-range interest

| Field | Value |
| --- | --- |
| Description | IF an interest outside 1 to 5 is submitted, THEN the service SHALL reject it with an error message. |
| Trigger | Recording or editing interest |
| Preconditions | The user is signed in and is a trip member. |
| Postconditions | No data changes. |
| Inputs | Interest |
| Outputs | Error message |
| Priority | Should |
| Verification | Test: submit 6 and 0; both rejected. |
| Related story | US-03 |

### FR-04.1: Create a vote

| Field | Value |
| --- | --- |
| Description | WHEN the creator sets a deadline and quorum for the places in the shared list, the service SHALL create a vote with status "Open". |
| Trigger | Vote creation request |
| Preconditions | The user is signed in and is the trip creator. The places are in the shared list; the deadline is in the future and at most one day before the trip start date (DE-F5); 1 ≤ quorum ≤ number of members. |
| Postconditions | An "Open" vote is stored. |
| Inputs | Places, deadline, quorum |
| Outputs | Vote ID |
| Priority | Must |
| Verification | Test: 5 members, quorum 3, deadline tomorrow; status "Open". |
| Related story | US-04 |

### FR-04.2: Reject an invalid vote

| Field | Value |
| --- | --- |
| Description | IF the deadline is in the past or later than one day before the trip start, or the quorum exceeds the number of members or is below 1, THEN the service SHALL reject vote creation with an error message. |
| Trigger | Vote creation request |
| Preconditions | The user is signed in and is the trip creator. |
| Postconditions | No vote is created. |
| Inputs | Deadline, quorum |
| Outputs | Deadline or quorum error message |
| Priority | Must |
| Verification | Test: yesterday's deadline, a deadline later than one day before the start, quorum 6 for 5 members; all rejected. |
| Related story | US-04 |

### FR-04.3: Show the vote to members

| Field | Value |
| --- | --- |
| Description | WHEN a vote is created, the service SHALL show it to all members. |
| Trigger | Vote created |
| Preconditions | The vote is "Open". |
| Postconditions | No data changes. |
| Inputs | Vote ID |
| Outputs | Places to score and deadline |
| Priority | Must |
| Verification | Test: all 5 members see the vote. |
| Related story | US-04 |

### FR-04.4: Record a vote

| Field | Value |
| --- | --- |
| Description | WHEN a member who has not voted submits a score from 1 to 5 for every place in the vote, the service SHALL record the scores. |
| Trigger | Scores submitted |
| Preconditions | The user is signed in and is a trip member. The vote is "Open" and the member has not voted. |
| Postconditions | The member's scores are stored. |
| Inputs | A score (1–5) per place |
| Outputs | Vote confirmation |
| Priority | Must |
| Verification | Test: one submission scoring every place is recorded. |
| Related story | US-04 |

### FR-04.5: Reject a second vote

| Field | Value |
| --- | --- |
| Description | IF the member has already voted, THEN the service SHALL reject a second vote. |
| Trigger | Scores submitted |
| Preconditions | The user is signed in and is a trip member. |
| Postconditions | The second submission is not recorded. |
| Inputs | Scores |
| Outputs | "You have already voted" message |
| Priority | Must |
| Verification | Test: two votes from one member; the second is rejected. |
| Related story | US-04 |

### FR-04.6: Close a valid vote

| Field | Value |
| --- | --- |
| Description | WHEN the deadline passes, the number of voters is at least the quorum and one place has the highest total score, the service SHALL set the vote status to "Closed (valid)". |
| Trigger | Deadline reached |
| Preconditions | The vote is "Open". |
| Postconditions | Status is "Closed (valid)". |
| Inputs | Deadline, number of voters, scores |
| Outputs | — |
| Priority | Must |
| Verification | Test: 3 voters and deadline passed; status "Closed (valid)". |
| Related story | US-04 |

### FR-04.7: Announce a valid result

| Field | Value |
| --- | --- |
| Description | WHEN a vote becomes "Closed (valid)", the service SHALL show the places as a leaderboard ranked by the sum of their scores. |
| Trigger | Valid closing |
| Preconditions | The vote is "Closed (valid)". |
| Postconditions | The result is visible to all members. |
| Inputs | — |
| Outputs | Leaderboard with each place's total score |
| Priority | Must |
| Verification | Test: each total equals the sum of the recorded scores and places are ranked by total. |
| Related story | US-04 |

### FR-04.8: Invalidate a vote

| Field | Value |
| --- | --- |
| Description | IF the deadline passes with fewer voters than the quorum, THEN the service SHALL set the status to "Invalid" and announce no winner. |
| Trigger | Deadline reached |
| Preconditions | The vote is "Open". |
| Postconditions | Status is "Invalid" with no winner. |
| Inputs | Deadline, vote count |
| Outputs | Invalid-result announcement |
| Priority | Must |
| Verification | Test: 2 voters with quorum 3; "Invalid" and no winner. |
| Related story | US-04 |

### FR-04.9: Extend the deadline

| Field | Value |
| --- | --- |
| Description | WHEN the creator extends the deadline of an "Invalid" vote to a future time, the service SHALL return it to "Open". |
| Trigger | Deadline extension |
| Preconditions | The user is signed in and is the trip creator. The vote is "Invalid"; the new deadline is at most one day before the trip start date (DE-F5). |
| Postconditions | Status "Open" with the new deadline; earlier scores are kept (AS-F2). |
| Inputs | New deadline |
| Outputs | Open vote |
| Priority | Must |
| Verification | Test: extend an invalid vote; "Open" and the earlier scores are kept. |
| Related story | US-04 |

### FR-04.10: Reject votes after closing

| Field | Value |
| --- | --- |
| Description | IF the vote is not "Open", THEN the service SHALL reject a new vote. |
| Trigger | Scores submitted |
| Preconditions | The user is signed in and is a trip member. |
| Postconditions | The vote is not recorded. |
| Inputs | Scores |
| Outputs | "Voting is closed" message |
| Priority | Should |
| Verification | Test: vote after the deadline; rejected. |
| Related story | US-04 |

### FR-04.11: Handle a tie

| Field | Value |
| --- | --- |
| Description | IF at the deadline the quorum is reached and two or more places are tied for the highest total score, THEN the service SHALL set the status to "Awaiting creator decision". |
| Trigger | Deadline reached |
| Preconditions | The vote is "Open" and voters ≥ quorum. |
| Postconditions | No final result yet; the creator must pick one of the tied options. |
| Inputs | Total scores |
| Outputs | Tie notice to the creator |
| Priority | Should |
| Verification | Test: two places with equal highest totals; status "Awaiting creator decision". |
| Related story | US-04 |

### FR-04.12: Creator's final choice

| Field | Value |
| --- | --- |
| Description | WHEN the creator selects one of the tied places, the service SHALL record it as the top-ranked place and set the status to "Closed (valid)". |
| Trigger | Creator's choice |
| Preconditions | The user is the creator and the vote is "Awaiting creator decision". |
| Postconditions | The final result is stored and visible to all members. |
| Inputs | Selected place |
| Outputs | Final result |
| Priority | Should |
| Verification | Test: choose one tied place; status "Closed (valid)" with that place ranked first. |
| Related story | US-04 |

### FR-04.13: Reject incomplete or out-of-range scores

| Field | Value |
| --- | --- |
| Description | IF a submission lacks a score for a place or has a score outside 1 to 5, THEN the service SHALL reject the whole submission with an error message. |
| Trigger | Scores submitted |
| Preconditions | The user is signed in and is a trip member. The vote is "Open". |
| Postconditions | No score is recorded. |
| Inputs | Scores |
| Outputs | Error message |
| Priority | Must |
| Verification | Test: omit one place, then submit 0 and 6; all rejected. |
| Related story | US-04 |

### FR-05.1: Aggregate by average

| Field | Value |
| --- | --- |
| Description | WHEN the creator requests aggregation, the service SHALL compute each place's group score as the average interest of the members who have a preference. |
| Trigger | Aggregation request |
| Preconditions | The user is signed in and is the trip creator. At least one interest is recorded. |
| Postconditions | Each place's average score is computed. |
| Inputs | Members' interests |
| Outputs | Score per place |
| Priority | Must |
| Verification | Test: interests 4 and 2 give score 3. |
| Related story | US-05 |

### FR-05.2: Aggregate by least misery

| Field | Value |
| --- | --- |
| Description | WHEN the creator requests aggregation, the service SHALL compute each place's group score as the lowest interest recorded for it (AS-F1). |
| Trigger | Aggregation request |
| Preconditions | The user is signed in and is the trip creator. At least one interest is recorded. |
| Postconditions | Each place's score by this method is computed. |
| Inputs | Members' interests |
| Outputs | Score per place |
| Priority | Must |
| Verification | Test: interests 4 and 2 give score 2. |
| Related story | US-05 |

### FR-05.3: Compare satisfaction of the two methods

| Field | Value |
| --- | --- |
| Description | WHEN both methods are computed, the service SHALL show, side by side for each method, the average satisfaction and the least satisfied member's satisfaction (satisfaction definition: OQ-F5). |
| Trigger | Aggregation finished |
| Preconditions | Scores of both methods are ready. |
| Postconditions | No data changes. |
| Inputs | Results of both methods |
| Outputs | Satisfaction comparison table |
| Priority | Must |
| Verification | Test: both values are shown for both methods. |
| Related story | US-05 |

### FR-05.4: Choose the aggregation method

| Field | Value |
| --- | --- |
| Description | WHEN the creator selects one of the two methods, the service SHALL record it as the trip's plan-building method. |
| Trigger | Method selection |
| Preconditions | The user is signed in and is the trip creator. |
| Postconditions | The selected method is stored. |
| Inputs | Method name |
| Outputs | Confirmation |
| Priority | Must |
| Verification | Test: select a method; it is stored in the trip. |
| Related story | US-05 |

### FR-05.5: Exclude a member without preferences

| Field | Value |
| --- | --- |
| Description | IF a member has recorded no preference, THEN the service SHALL leave them out of the calculation. |
| Trigger | Aggregation request |
| Preconditions | The user is signed in and is the trip creator. |
| Postconditions | The member is not included. |
| Inputs | Members' interests |
| Outputs | — |
| Priority | Must |
| Verification | Test: 5 members, one without preference; computed with 4. |
| Related story | US-05 |

### FR-05.6: List members without preferences

| Field | Value |
| --- | --- |
| Description | WHEN a member is left out of the calculation, the service SHALL show their name in a "No preference" list. |
| Trigger | Member excluded |
| Preconditions | A member has no preference. |
| Postconditions | No data changes. |
| Inputs | — |
| Outputs | List of members without preferences |
| Priority | Must |
| Verification | Test: the member's name appears in the list. |
| Related story | US-05 |

### FR-05.7: Recalculate after an interest change

| Field | Value |
| --- | --- |
| Description | WHEN an interest is recorded or edited, the service SHALL recalculate the group score of the affected place (timing: OQ-F3). |
| Trigger | Interest recorded or edited |
| Preconditions | Aggregation has been computed before. |
| Postconditions | The group score matches the latest interests. |
| Inputs | New interest |
| Outputs | Updated score |
| Priority | Should |
| Verification | Test: edit an interest; that place's group score changes. |
| Related story | US-05 |

### FR-05.8: REMOVED

| Field | Value |
| --- | --- |
| Description | Removed following the answer to OQ-F6 (S5 ratings are only shown to users and are not combined with preferences). |
| Trigger | — |
| Preconditions | — |
| Postconditions | — |
| Inputs | — |
| Outputs | — |
| Priority | Removed |
| Verification | — |
| Related story | US-05 |

### FR-05.9: REMOVED

| Field | Value |
| --- | --- |
| Description | Removed following the answer to OQ-F6 (S5 ratings are only shown to users and are not combined with preferences). |
| Trigger | — |
| Preconditions | — |
| Postconditions | — |
| Inputs | — |
| Outputs | — |
| Priority | Removed |
| Verification | — |
| Related story | US-05 |

### FR-05.10: REMOVED

| Field | Value |
| --- | --- |
| Description | Removed following the answer to OQ-F6. |
| Trigger | — |
| Preconditions | — |
| Postconditions | — |
| Inputs | — |
| Outputs | — |
| Priority | Removed |
| Verification | — |
| Related story | US-05 |

### FR-06.1: Get opening hours and travel times

| Field | Value |
| --- | --- |
| Description | WHEN the creator requests plan generation, the service SHALL get the opening hours and travel times of the trip's places from Facilities & Transportation. |
| Trigger | Plan generation request |
| Preconditions | The user is signed in and is the trip creator. An aggregation method is selected (FR-05.4). |
| Postconditions | The input data is available to the algorithm. |
| Inputs | Places, trip days |
| Outputs | Opening hours, travel times |
| Priority | Must |
| Verification | Test: request generation; hours and time matrix are received from a test service. |
| Related story | US-06 |

### FR-06.2: Arrange daily stops

| Field | Value |
| --- | --- |
| Description | WHEN the data is received, the service SHALL arrange the order and time of each day's stops with a heuristic algorithm. |
| Trigger | Data received |
| Preconditions | FR-06.1 data is available. |
| Postconditions | A day-by-day, hour-by-hour draft is built. |
| Inputs | Data and group scores |
| Outputs | Draft plan |
| Priority | Must |
| Verification | Test: 8 places and 3 days; a day-by-day draft is built. |
| Related story | US-06 |

### FR-06.3: Respect opening hours

| Field | Value |
| --- | --- |
| Description | The service SHALL place every stop within the opening hours of its place. |
| Trigger | Plan generation |
| Preconditions | — |
| Postconditions | No stop is outside opening hours. |
| Inputs | Opening hours |
| Outputs | Plan |
| Priority | Must |
| Verification | Inspection (automated): no stop is outside opening hours. |
| Related story | US-06 |

### FR-06.4: Respect travel time

| Field | Value |
| --- | --- |
| Description | The service SHALL leave at least the travel time between every two consecutive stops. |
| Trigger | Plan generation |
| Preconditions | — |
| Postconditions | Every gap is at least the travel time. |
| Inputs | Travel time matrix |
| Outputs | Plan |
| Priority | Must |
| Verification | Test: every consecutive gap ≥ travel time. |
| Related story | US-06 |

### FR-06.5: Place fixed-time events

| Field | Value |
| --- | --- |
| Description | The service SHALL place each event exactly at its scheduled time with no stop overlapping it. |
| Trigger | Plan generation |
| Preconditions | The event has been received from S3. |
| Postconditions | The event is at its time with no overlap. |
| Inputs | Event session |
| Outputs | Plan |
| Priority | Must |
| Verification | Test: event on day two at 18:00; exact time, no overlap. |
| Related story | US-06 |

### FR-06.6: Validate the plan

| Field | Value |
| --- | --- |
| Description | WHEN a draft is built, the service's independent validator SHALL check it for time conflicts. |
| Trigger | Draft built |
| Preconditions | A draft exists. |
| Postconditions | The validation result is recorded. |
| Inputs | Draft |
| Outputs | Result (conflict or no conflict) |
| Priority | Must |
| Verification | Test: the validator detects an injected conflict. |
| Related story | US-06 |

### FR-06.7: Show a valid plan

| Field | Value |
| --- | --- |
| Description | WHEN validation finds no conflict, the service SHALL record the plan as the active version and show it. |
| Trigger | Validation passed |
| Preconditions | — |
| Postconditions | The active version is stored. |
| Inputs | Valid plan |
| Outputs | Day-by-day plan |
| Priority | Must |
| Verification | Test: a sound draft becomes the active version. |
| Related story | US-06 |

### FR-06.8: Reject a conflicting plan

| Field | Value |
| --- | --- |
| Description | IF the validator finds a conflict, THEN the service SHALL NOT record the draft as the active version. |
| Trigger | Validation found a conflict |
| Preconditions | — |
| Postconditions | No active version is created. |
| Inputs | Conflicts |
| Outputs | Conflict report |
| Priority | Must |
| Verification | Test: a conflicting plan does not become active. |
| Related story | US-06 |

### FR-06.9: Stop without travel time

| Field | Value |
| --- | --- |
| Description | IF travel time data is unavailable, THEN the service SHALL stop plan generation and state the reason (fail-closed). |
| Trigger | Plan generation request |
| Preconditions | The user is signed in and is the trip creator. |
| Postconditions | No plan is built. |
| Inputs | — |
| Outputs | Error message |
| Priority | Must |
| Verification | Test: remove travel time data; no plan and an error. |
| Related story | US-06 |

### FR-06.10: Build without S3 or S7

| Field | Value |
| --- | --- |
| Description | IF S3 or S7 does not respond, THEN the service SHALL build the plan without that service's data. |
| Trigger | Plan generation request |
| Preconditions | The user is signed in and is the trip creator. |
| Postconditions | The plan is built without that data. |
| Inputs | — |
| Outputs | Plan |
| Priority | Must |
| Verification | Test: switch S3 off; the plan is built without events. |
| Related story | US-06 |

### FR-06.11: Mark affected stops

| Field | Value |
| --- | --- |
| Description | WHEN the plan is built without S3 or S7 data, the service SHALL mark the affected stops and show a message. |
| Trigger | Plan built without S3/S7 |
| Preconditions | FR-06.10 was executed. |
| Postconditions | Affected stops are marked. |
| Inputs | — |
| Outputs | Message and marks |
| Priority | Must |
| Verification | Test: switch S7 off; historical stops are marked. |
| Related story | US-06 |

### FR-06.12: List places left out

| Field | Value |
| --- | --- |
| Description | IF not all places fit in the days available, THEN the service SHALL show the list of places left out (lowest group score removed first, AS-F3). |
| Trigger | Plan generation |
| Preconditions | — |
| Postconditions | The left-out places are known. |
| Inputs | Places, capacity |
| Outputs | Left-out list |
| Priority | Must |
| Verification | Test: 20 places in 1 day; the list is shown. |
| Related story | US-06 |

### FR-06.13: Get events from S3

| Field | Value |
| --- | --- |
| Description | WHEN the creator requests plan generation, the service SHALL get the event sessions of the trip days from S3. |
| Trigger | Plan generation request |
| Preconditions | The user is signed in and is the trip creator. An aggregation method is selected (FR-05.4). |
| Postconditions | The data is available to the algorithm. |
| Inputs | Trip days |
| Outputs | Event sessions |
| Priority | Must |
| Verification | Test: sessions are received from a test S3. |
| Related story | US-06 |

### FR-06.14: Get visiting conditions from S7

| Field | Value |
| --- | --- |
| Description | WHEN the creator requests plan generation, the service SHALL get the visiting hours and conditions of historical sites from S7. |
| Trigger | Plan generation request |
| Preconditions | The user is signed in and is the trip creator. An aggregation method is selected (FR-05.4). |
| Postconditions | The data is available to the algorithm. |
| Inputs | Historical places |
| Outputs | Visiting conditions |
| Priority | Must |
| Verification | Test: request with a historical place; conditions received from a test S7. |
| Related story | US-06 |

### FR-06.15: Report conflicts

| Field | Value |
| --- | --- |
| Description | WHEN the validator finds a conflict, the service SHALL show the conflict details (stops and times) to the creator. |
| Trigger | Validation found a conflict |
| Preconditions | — |
| Postconditions | — |
| Inputs | Conflicts |
| Outputs | Conflict report |
| Priority | Must |
| Verification | Test: the conflicting stops and times are shown. |
| Related story | US-06 |

### FR-06.16: Get route data from S6

| Field | Value |
| --- | --- |
| Description | WHEN the creator requests plan generation and has selected a walking or cycling route for the trip, the service SHALL get that route's information from S6. |
| Trigger | Plan generation request |
| Preconditions | The user is the creator and at least one route is selected. |
| Postconditions | Route information is available to the algorithm. |
| Inputs | Selected route IDs |
| Outputs | Route name, type and duration |
| Priority | Could |
| Verification | Test: request with one walking route; data received from a test S6. |
| Related story | US-06 |

### FR-06.17: Schedule a route-based stop

| Field | Value |
| --- | --- |
| Description | WHEN route information is received from S6, the service SHALL place the route-based stop in the day plan with the duration of that route. |
| Trigger | Route information received |
| Preconditions | FR-06.16 was executed. |
| Postconditions | The stop is in the plan with the route's duration, respecting opening hours and travel time. |
| Inputs | Route information |
| Outputs | Day plan |
| Priority | Could |
| Verification | Test: a 2-hour route gives a 2-hour stop with no overlap. |
| Related story | US-06 |

### FR-06.18: Build without S6

| Field | Value |
| --- | --- |
| Description | IF S6 does not respond, THEN the service SHALL build the plan without route information. |
| Trigger | Plan generation request |
| Preconditions | The user is the creator. |
| Postconditions | The plan is built without the route-based stop. |
| Inputs | — |
| Outputs | Message that route information is missing |
| Priority | Could |
| Verification | Test: switch S6 off; plan is built and the message shown. |
| Related story | US-06 |

### FR-06.19: Set a visit duration

| Field | Value |
| --- | --- |
| Description | WHEN a member sets a visit duration for a place in the shared list, the service SHALL save it for plan generation; a place without one SHALL get 90 minutes. |
| Trigger | Duration submitted |
| Preconditions | The user is a member of the trip. |
| Postconditions | The value is saved for the trip. |
| Inputs | Place, duration in minutes |
| Outputs | Saved value |
| Priority | Must |
| Verification | Test: a place set to 60 minutes gets a 60-minute stop; a place without a value gets 90 minutes. |
| Related story | US-06 |

### FR-06.20: Select a route

| Field | Value |
| --- | --- |
| Description | WHEN the creator selects an S6 route for the trip, the service SHALL save the selection for plan generation. |
| Trigger | Route selected |
| Preconditions | The user is the creator. |
| Postconditions | The value is saved for the trip. |
| Inputs | Route ID |
| Outputs | Saved value |
| Priority | Could |
| Verification | Test: the selected route is used in plan generation. |
| Related story | US-06 |

### FR-07.1: Show the latest version

| Field | Value |
| --- | --- |
| Description | WHEN a member requests the plan, the service SHALL show the latest active version with its version number. |
| Trigger | Plan view request |
| Preconditions | The user is signed in and is a trip member. An active version exists. |
| Postconditions | No data changes. |
| Inputs | Trip ID |
| Outputs | Plan and version number |
| Priority | Should |
| Verification | Test: the latest version and correct number are shown. |
| Related story | US-07 |

### FR-07.2: Compare a change with the current version

| Field | Value |
| --- | --- |
| Description | WHEN a member moves or removes a stop, the service SHALL compare the change with the current plan version. |
| Trigger | Change submitted |
| Preconditions | The user is signed in and is a trip member. The trip is not "Ended". |
| Postconditions | The comparison result (conflict, overlap or no problem) is known. |
| Inputs | Stop, change, base version |
| Outputs | Comparison result |
| Priority | Should |
| Verification | Test: move a stop; the comparison result is recorded. |
| Related story | US-07 |

### FR-07.3: Save a non-conflicting change

| Field | Value |
| --- | --- |
| Description | IF there is no conflict and no time overlap, THEN the service SHALL save the change and create a new version. |
| Trigger | Comparison found no problem |
| Preconditions | — |
| Postconditions | The new active version is stored. |
| Inputs | Change |
| Outputs | New version number |
| Priority | Should |
| Verification | Test: a non-conflicting change creates version n+1. |
| Related story | US-07 |

### FR-07.4: Show the change to everyone

| Field | Value |
| --- | --- |
| Description | WHEN a change is saved, the service SHALL show it in every member's plan. |
| Trigger | Change saved |
| Preconditions | A new version has been created. |
| Postconditions | — |
| Inputs | — |
| Outputs | Updated plan |
| Priority | Should |
| Verification | Test: a second member sees the change. |
| Related story | US-07 |

### FR-07.5: Reject a conflicting change

| Field | Value |
| --- | --- |
| Description | IF another member changed the same stop after this member's base version, THEN the service SHALL NOT save the change. |
| Trigger | Change submitted |
| Preconditions | The base version is stale. |
| Postconditions | The change is not saved. |
| Inputs | Base version |
| Outputs | Conflict notice |
| Priority | Should |
| Verification | Test: submit with an old base version; rejected. |
| Related story | US-07 |

### FR-07.6: Show both conflicting changes

| Field | Value |
| --- | --- |
| Description | WHEN a conflict is detected, the service SHALL show both changes to the member whose change was rejected, to choose (AS-F4). |
| Trigger | Conflict detected |
| Preconditions | — |
| Postconditions | Both changes are shown for selection. |
| Inputs | — |
| Outputs | The two changes |
| Priority | Should |
| Verification | Test: after a conflict both changes are shown. |
| Related story | US-07 |

### FR-07.7: Save the chosen change

| Field | Value |
| --- | --- |
| Description | WHEN the member chooses one of the two conflicting changes, the service SHALL save it as a new version. |
| Trigger | Change chosen |
| Preconditions | A conflict is open. |
| Postconditions | The new version is stored. |
| Inputs | Choice |
| Outputs | Version number |
| Priority | Should |
| Verification | Test: choose one; a new version is created. |
| Related story | US-07 |

### FR-07.8: Reject an overlapping change

| Field | Value |
| --- | --- |
| Description | IF a change creates a time overlap with another stop, THEN the service SHALL reject it and show the conflict. |
| Trigger | Comparison found an overlap |
| Preconditions | — |
| Postconditions | The change is not saved. |
| Inputs | Change |
| Outputs | Conflict display |
| Priority | Should |
| Verification | Test: an overlapping move is rejected with the conflict shown. |
| Related story | US-07 |

### FR-07.9: Mark the trip as planned

| Field | Value |
| --- | --- |
| Description | WHEN the creator finalizes the current version, the service SHALL set the trip status to "Planned" (from scenario step 6; no separate story, OQ-F1). |
| Trigger | Version finalized |
| Preconditions | The user is signed in and is the trip creator. An active version exists and the trip is "In planning". |
| Postconditions | Trip status is "Planned". |
| Inputs | Version number |
| Outputs | Trip status |
| Priority | Should |
| Verification | Test: finalize; status becomes "Planned". |
| Related story | US-07 |

### FR-08.1: Mark a closed stop

| Field | Value |
| --- | --- |
| Description | WHEN S4 announces the closure of a place that is in the trip plan, the service SHALL mark the stop as "Closed". |
| Trigger | S4 notice |
| Preconditions | The trip is planned or in progress. |
| Postconditions | The stop is marked. |
| Inputs | Closure notice |
| Outputs | — |
| Priority | Should |
| Verification | Test: a museum closure from a test S4; the stop is marked. |
| Related story | US-08 |

### FR-08.2: Ignore unrelated notices

| Field | Value |
| --- | --- |
| Description | IF the closed place is not in the plan, THEN the service SHALL NOT change the plan. |
| Trigger | S4 notice |
| Preconditions | — |
| Postconditions | The plan is unchanged. |
| Inputs | Closure notice |
| Outputs | — |
| Priority | Should |
| Verification | Test: notice for a place outside the plan; no change. |
| Related story | US-08 |

### FR-08.3: Propose a replacement

| Field | Value |
| --- | --- |
| Description | WHEN a stop is marked closed, the service SHALL propose a replacement for the rest of that day's plan. |
| Trigger | Stop marked |
| Preconditions | The stop is marked. |
| Postconditions | A proposal "Awaiting group approval" is created. |
| Inputs | Day plan |
| Outputs | Replacement plan |
| Priority | Should |
| Verification | Test: after marking, a replacement for the rest of the day is built. |
| Related story | US-08 |

### FR-08.4: Validate the replacement

| Field | Value |
| --- | --- |
| Description | WHEN a replacement is built, the service SHALL validate it before showing it. |
| Trigger | Replacement built |
| Preconditions | — |
| Postconditions | The replacement has no conflict. |
| Inputs | Replacement |
| Outputs | Validation result |
| Priority | Should |
| Verification | Test: the replacement passes the validator. |
| Related story | US-08 |

### FR-08.5: Show the replacement to the group

| Field | Value |
| --- | --- |
| Description | WHEN a valid replacement is built, the service SHALL show it to all members for review and approval vote. |
| Trigger | Validation passed |
| Preconditions | — |
| Postconditions | — |
| Inputs | — |
| Outputs | Replacement with approve/reject options |
| Priority | Should |
| Verification | Test: all members see it. |
| Related story | US-08 |

### FR-08.6: Record approval votes

| Field | Value |
| --- | --- |
| Description | WHEN a member approves or rejects the replacement, the service SHALL record the vote. The member MAY change the vote until the deadline; the latest vote replaces the previous one and the service SHALL update the vote counts after every change. |
| Trigger | Member vote |
| Preconditions | The user is signed in and is a trip member. The proposal is "Awaiting approval". |
| Postconditions | The vote is stored. |
| Inputs | Approve or reject |
| Outputs | — |
| Priority | Should |
| Verification | Test: one member's approval is recorded. A changed vote updates the counts and the member is counted once. |
| Related story | US-08 |

### FR-08.7: Replace the plan after approval

| Field | Value |
| --- | --- |
| Description | WHEN the vote deadline passes and more than half of the members who voted approve the replacement (AS-F5), the service SHALL record it as the active plan version. |
| Trigger | Vote deadline passed |
| Preconditions | The proposal is "Awaiting approval". |
| Postconditions | The replacement is the new active version. |
| Inputs | Votes |
| Outputs | New version number |
| Priority | Should |
| Verification | Test: 5 members, 2 approve, 1 rejects, 2 do not vote; after the deadline the replacement becomes active. |
| Related story | US-08 |

### FR-08.8: Deactivate the previous version

| Field | Value |
| --- | --- |
| Description | WHEN the replacement is applied, the service SHALL NOT show the previous version as active. |
| Trigger | Replacement applied |
| Preconditions | — |
| Postconditions | The previous version is "Replaced". |
| Inputs | — |
| Outputs | — |
| Priority | Should |
| Verification | Test: the previous version is "Replaced". |
| Related story | US-08 |

### FR-08.9: Keep the plan after rejection

| Field | Value |
| --- | --- |
| Description | WHEN the vote deadline passes and more than half of the members who voted reject the replacement, or no member has voted, the service SHALL keep the previous plan (with the closure mark) unchanged. |
| Trigger | Vote deadline passed |
| Preconditions | The proposal is "Awaiting approval". |
| Postconditions | The proposal is "Rejected". |
| Inputs | Votes |
| Outputs | — |
| Priority | Should |
| Verification | Test: 3 rejections of 5, and a separate case with no votes; the plan is unchanged. |
| Related story | US-08 |

### FR-08.10: Report a missing replacement

| Field | Value |
| --- | --- |
| Description | IF no replacement can be built for the closed stop, THEN the service SHALL inform the creator. |
| Trigger | Replacement building failed |
| Preconditions | — |
| Postconditions | — |
| Inputs | — |
| Outputs | Notification to the creator |
| Priority | Should |
| Verification | Test: the creator is notified. |
| Related story | US-08 |

### FR-08.11: Provide trip information to S4

| Field | Value |
| --- | --- |
| Description | WHEN the active version of a planned trip is recorded or replaced, the service SHALL make the trip information (places and times) available to S4. |
| Trigger | Active version recorded or changed |
| Preconditions | The trip is "Planned" or "In progress". |
| Postconditions | S4 has the latest information. |
| Inputs | Active plan |
| Outputs | Trip information for S4 |
| Priority | Should |
| Verification | Test: a test S4 reads the same information. |
| Related story | US-08 |

### FR-08.12: Creator decides a tie

| Field | Value |
| --- | --- |
| Description | WHEN the vote deadline has passed and the approve and reject votes on the replacement are equal and at least one of each exists, the service SHALL apply the creator's final decision (approve or reject). |
| Trigger | Creator's choice after a tie |
| Preconditions | The proposal is "Awaiting approval", votes are tied and the user is the creator. |
| Postconditions | The replacement is applied or rejected as decided. |
| Inputs | Approve or reject |
| Outputs | Active plan version |
| Priority | Should |
| Verification | Test: 4 members, 2 against 2; the creator's decision is applied. |
| Related story | US-08 |

### FR-09.1: Record attendance

| Field | Value |
| --- | --- |
| Description | WHEN a member records attendance at a stop, the service SHALL store it with the recording time (self-declared, AS-F6). |
| Trigger | Attendance submitted |
| Preconditions | The user is signed in and is a trip member. The stop is in the active plan and the trip is not "Ended". |
| Postconditions | Attendance (member, stop, time) is stored. |
| Inputs | Stop ID |
| Outputs | Confirmation |
| Priority | Should |
| Verification | Test: record attendance; check time and stop. |
| Related story | US-09 |

### FR-09.2: Reject attendance for an unknown stop

| Field | Value |
| --- | --- |
| Description | IF the stop is not in the plan, THEN the service SHALL reject the attendance. |
| Trigger | Attendance submitted |
| Preconditions | The user is signed in and is a trip member. |
| Postconditions | Attendance is not recorded. |
| Inputs | Stop ID |
| Outputs | Error message |
| Priority | Should |
| Verification | Test: a non-existent stop ID is rejected. |
| Related story | US-09 |

### FR-09.3: Prevent duplicate attendance

| Field | Value |
| --- | --- |
| Description | IF the member already recorded attendance for that stop, THEN the service SHALL NOT create a duplicate record. |
| Trigger | Attendance submitted |
| Preconditions | The user is signed in and is a trip member. |
| Postconditions | No second record. |
| Inputs | Stop ID |
| Outputs | — |
| Priority | Should |
| Verification | Test: record twice; one record. |
| Related story | US-09 |

### FR-09.4: Issue a single-use review permit

| Field | Value |
| --- | --- |
| Description | WHEN attendance is recorded, the service SHALL issue a single-use review permit for that member and stop and make it available to S5 (the review itself is written in S5). |
| Trigger | Attendance recorded |
| Preconditions | The attendance is stored. |
| Postconditions | An unused permit for the member and stop is stored. |
| Inputs | Recorded attendance |
| Outputs | Review permit |
| Priority | Should |
| Verification | Test: a test S5 receives an unused permit. |
| Related story | US-09 |

### FR-09.5: Retry when S5 is down

| Field | Value |
| --- | --- |
| Description | IF S5 is unavailable, THEN the service SHALL keep the permit delivery in a queue and retry later. |
| Trigger | Sending the confirmation to S5 |
| Preconditions | The attendance is stored. |
| Postconditions | The confirmation is in the retry queue. |
| Inputs | Attendance |
| Outputs | — |
| Priority | Should |
| Verification | Test: S5 off, permit stays queued; sent after S5 returns. |
| Related story | US-09 |

### FR-09.6: Start the trip

| Field | Value |
| --- | --- |
| Description | WHEN the first attendance is recorded on a "Planned" trip, the service SHALL set the trip status to "In progress". |
| Trigger | First attendance |
| Preconditions | The trip is "Planned". |
| Postconditions | Status "In progress". |
| Inputs | — |
| Outputs | — |
| Priority | Should |
| Verification | Test: first attendance sets "In progress". |
| Related story | US-09 |

### FR-09.7: End the trip

| Field | Value |
| --- | --- |
| Description | WHEN the creator declares the trip over, the service SHALL set the trip status to "Ended" (AS-F7). |
| Trigger | End declared |
| Preconditions | The user is signed in and is the trip creator. The trip is "Planned" or "In progress". |
| Postconditions | Status "Ended". |
| Inputs | — |
| Outputs | Trip status |
| Priority | Should |
| Verification | Test: declare the end; status "Ended". |
| Related story | US-09 |

### FR-09.8: Provide the executed itinerary to S8

| Field | Value |
| --- | --- |
| Description | WHEN S8 requests the executed itinerary, the service SHALL return the list of confirmed stops of the trip. |
| Trigger | S8 request |
| Preconditions | The trip is "Ended". |
| Postconditions | No data changes. |
| Inputs | Trip ID |
| Outputs | Trip ID, destination, start date, duration; per confirmed stop: place ID and name, planned day and time, attendance time, number of attendees (no identities) |
| Priority | Should |
| Verification | Test: a test S8 gets only confirmed stops. |
| Related story | US-09 |

### FR-09.9: Check and consume a permit

| Field | Value |
| --- | --- |
| Description | WHEN S5 checks the review permit of a member and stop, the service SHALL, if an unused permit exists, confirm it and record it as used. |
| Trigger | Permit check from S5 |
| Preconditions | An unused permit exists for that member and stop. |
| Postconditions | The permit is "Used". |
| Inputs | Member ID, stop ID |
| Outputs | Permit confirmation |
| Priority | Should |
| Verification | Test: a test S5 checks once; confirmed and marked "Used". |
| Related story | US-09 |

### FR-09.10: Reject an invalid permit

| Field | Value |
| --- | --- |
| Description | IF the permit does not exist or is already used, THEN the service SHALL reject S5's check. |
| Trigger | Permit check from S5 |
| Preconditions | The permit is missing or used. |
| Postconditions | No data changes. |
| Inputs | Member ID, stop ID |
| Outputs | Rejection with reason |
| Priority | Should |
| Verification | Test: a repeat check and a fake permit are both rejected. |
| Related story | US-09 |

### FR-10.1: Get Story stops

| Field | Value |
| --- | --- |
| Description | WHEN the creator asks to add a published Story, the service SHALL get its stops from S8. |
| Trigger | Add-Story request |
| Preconditions | The user is signed in and is the trip creator. The Story is published. |
| Postconditions | The stop list is received. |
| Inputs | Story ID |
| Outputs | Story stops |
| Priority | Should |
| Verification | Test: receive 5 stops from a test S8. |
| Related story | US-10 |

### FR-10.2: Add stops to the shared list

| Field | Value |
| --- | --- |
| Description | WHEN the stops are received, the service SHALL add them to the shared list as suggested places. |
| Trigger | Stops received |
| Preconditions | — |
| Postconditions | The stops are in the shared list. |
| Inputs | Stops |
| Outputs | Updated shared list |
| Priority | Should |
| Verification | Test: 5 stops appear in the list. |
| Related story | US-10 |

### FR-10.3: Reject an unpublished Story

| Field | Value |
| --- | --- |
| Description | IF the Story is unpublished or does not exist, THEN the service SHALL reject the addition with a message giving the reason. |
| Trigger | Add-Story request |
| Preconditions | The user is signed in and is the trip creator. |
| Postconditions | Nothing is added. |
| Inputs | Story ID |
| Outputs | Error message |
| Priority | Should |
| Verification | Test: unpublished Story; nothing added, error shown. |
| Related story | US-10 |

### FR-10.4: Report failure when S8 is down

| Field | Value |
| --- | --- |
| Description | IF S8 does not respond, THEN the service SHALL report that the request was not carried out. |
| Trigger | Add-Story request |
| Preconditions | The user is signed in and is the trip creator. |
| Postconditions | The trip is unchanged. |
| Inputs | — |
| Outputs | Error message |
| Priority | Should |
| Verification | Test: S8 off; message and unchanged trip. |
| Related story | US-10 |

### FR-10.5: Prevent duplicate additions

| Field | Value |
| --- | --- |
| Description | IF a stop is already in the shared list, THEN the service SHALL NOT add it again. |
| Trigger | Adding a stop |
| Preconditions | — |
| Postconditions | No duplicate is created. |
| Inputs | Stops |
| Outputs | — |
| Priority | Should |
| Verification | Test: add an existing stop; no second record. |
| Related story | US-10 |

### FR-10.6: Show the added stops

| Field | Value |
| --- | --- |
| Description | WHEN the stops have been added, the service SHALL show them to the creator for review; the plan is updated by generating it again (US-06). |
| Trigger | Addition finished |
| Preconditions | — |
| Postconditions | — |
| Inputs | — |
| Outputs | List of added stops |
| Priority | Should |
| Verification | Test: the new stops are shown. |
| Related story | US-10 |



## 6. Non-functional requirements

### NFR-01.1: Response time of normal operations

| Field | Value |
| --- | --- |
| Type | Performance |
| Description | The service SHALL perform trip creation, list viewing, interest recording and voting within a bounded response time. |
| Fit criterion | With 10 concurrent users and 100 mixed requests, 95th percentile response time ≤ 1 s, dependent data ready in advance (proposed). |
| Verification | Test: load test on the course environment, timing from request receipt to response. |
| Rationale | The five-person scenario and avoiding the slowness reported in CS-01. |
| Priority | Should |
| Related story or source | US-01, US-03, US-04, US-07; CS-01 |

### NFR-02.1: Role and membership access control

| Field | Value |
| --- | --- |
| Type | Security / access control |
| Description | The service SHALL restrict access to trip data and operations by the user's role and membership in that trip. |
| Fit criterion | Creator: invite, create/extend votes, decide ties, aggregate, generate and finalize the plan, end the trip. Accepted member (including creator): view group data, record own interest and vote, edit the plan, record own attendance. Invited but not accepted: only accept or reject own invitation. Non-member: no access to trip data. All unauthorized requests are rejected and data is unchanged. |
| Verification | Test: API test with the four roles and tampered trip/member IDs; a non-creator's tie decision is rejected; data check. |
| Rationale | Trip privacy and role separation; only the creator changes core information (scenario); no unnecessary disclosure of email, votes or preferences. |
| Priority | Must |
| Related story or source | US-01 to US-10; FR-02.1, FR-04.1, FR-04.12, FR-07.3, FR-07.9, FR-08.12, FR-09.1; CS-02; scenario step 1; DE-F6 |

### NFR-02.2: Retention of personal data

| Field | Value |
| --- | --- |
| Type | Privacy / retention |
| Description | The service SHALL delete or irreversibly anonymize the personal data S2 owns after its retention period. |
| Fit criterion | Proposed: invitation email at most 30 days after acceptance, rejection or expiry; member IDs, preferences, votes and attendance at most 180 days after trip end; backups follow the purge policy too. Trips without an end and backup periods: OQ-N5. Review permits follow the same policy; permit validity: OQ-F14. |
| Verification | Test: simulated clock, data inspection and backup policy. |
| Rationale | Data minimization while leaving time to use S5 and S8; the final periods need team approval and a contract. |
| Priority | Must |
| Related story or source | US-02, US-03, US-04, US-09 |

### NFR-03.1: S1 unavailability

| Field | Value |
| --- | --- |
| Type | Resilience |
| Description | IF S1 is slow or unavailable, THEN the service SHALL inform the member that area suggestions are unavailable. |
| Fit criterion | With S1 down or not responding within 2 s, the message appears within 3 s and other trip features keep working (proposed). |
| Verification | Test: mock switched off and delayed responses. |
| Rationale | The member must know why no suggestions are shown, and the failure must not affect other trip features. |
| Priority | Must |
| Related story or source | US-03; FR-03.2 |

### NFR-03.2: Facilities & Transportation unavailability

| Field | Value |
| --- | --- |
| Type | Resilience |
| Description | IF valid place information from Facilities & Transportation is unavailable, THEN the service SHALL NOT record the place (fail-closed). |
| Fit criterion | On error or no response within 2 s, no new place is stored and an error is reported within 3 s (proposed). |
| Verification | Test: fault injection, comparing data before and after. |
| Rationale | Prevent invalid IDs or information from entering. |
| Priority | Must |
| Related story or source | US-03; FR-03.8 |

### NFR-05.2: Declared preferences only

| Field | Value |
| --- | --- |
| Type | Privacy / limitation |
| Description | The service SHALL aggregate using only members' declared preferences and SHALL NOT collect behavioural data for it. |
| Fit criterion | Code and data model inspection shows no click history, location or behavioural data as aggregation input. |
| Verification | Inspection: code and algorithm input. |
| Rationale | Explicit Phase 2 requirement and AS-F6. |
| Priority | Must |
| Related story or source | US-05; FR-05.1, FR-05.2 |

### NFR-06.1: Plan generation time

| Field | Value |
| --- | --- |
| Type | Performance |
| Description | The service SHALL generate a plan within a bounded time. |
| Fit criterion | In 20 independent runs with 5 members, 3 days and 8 places, complete data ready, 95th percentile ≤ 5 s (proposed). |
| Verification | Test: timing with a fixed travel time matrix, recording the environment. |
| Rationale | Team scenario size and US-06; avoid a slow optimizer. |
| Priority | Should |
| Related story or source | US-06; FR-06.2, FR-06.6; CS-01 |

### NFR-06.2: No travel time, no plan

| Field | Value |
| --- | --- |
| Type | Resilience |
| Description | IF valid travel time is unavailable, THEN the service SHALL NOT build a new plan (fail-closed). |
| Fit criterion | If valid data is not available after a 2 s timeout for the required call, no new version is recorded and the reason is reported (timeout proposed). |
| Verification | Test: base service cut off with no valid cached data. |
| Rationale | A plan cannot be guaranteed without travel time. |
| Priority | Must |
| Related story or source | US-06; FR-06.9 |

### NFR-06.3: Degraded planning without S3, S7 or S6

| Field | Value |
| --- | --- |
| Type | Resilience |
| Description | IF S3, S7 or S6 data is unavailable, THEN the service SHALL generate the plan and report the data limitation (graceful degradation); without S6 no route-based stop without route data is included. |
| Fit criterion | Cutting each service separately, or no response within 2 s, reports the limitation; stops affected by S3 or S7 are marked and, without S6, the route-based stop is removed; missing data is not treated as valid (timeout proposed). |
| Verification | Test: mocks; check marks, message and no route-based stop when S6 is cut. |
| Rationale | Keep planning without hiding limitations. |
| Priority | Must |
| Related story or source | US-06; FR-06.10, FR-06.11, FR-06.16 to FR-06.18; DE-F4 |

### NFR-06.4: No conflicting plan stored

| Field | Value |
| --- | --- |
| Type | Reliability |
| Description | The service SHALL NOT store a plan with a time conflict as a valid version. |
| Fit criterion | On a test set with overlap, invalid opening hours, insufficient gaps and fixed-time events, no invalid sample with complete data is accepted. |
| Verification | Test: independent validator with valid and invalid samples. |
| Rationale | The plan must be feasible; with incomplete data, validity is limited to the available data. |
| Priority | Must |
| Related story or source | US-06, US-07, US-08; FR-06.3 to FR-06.8; FR-07.8, FR-08.4 |

### NFR-06.5: Data only through owners' interfaces

| Field | Value |
| --- | --- |
| Type | Constraint (architecture) |
| Description | The service SHALL get data owned by other services only through the owner's API or events. |
| Fit criterion | No direct connection to other services' databases; travel time only from Facilities & Transportation and a cache of that source; walking and cycling route data only from S6. |
| Verification | Inspection of code, connection settings and contracts; real connection shown in integration test. |
| Rationale | Phase 2 requirement; no dependence on fake data in the final version. |
| Priority | Must |
| Related story or source | US-03, US-05, US-06, US-08 to US-10; FR-06.16 to FR-06.18 |

### NFR-06.6: Heuristic versus greedy (R&D)

| Field | Value |
| --- | --- |
| Type | R&D / algorithm quality |
| Description | The team SHALL compare the quality of the heuristic algorithm with a greedy method on the same data. |
| Fit criterion | Proposed: 12 sample trips in 3 areas, 3 or 4 days, 5 or 8 members, preferences 1–5; same real travel time matrix, opening hours and fixed events. Per method report valid visits, total travel and waiting minutes and lowest member satisfaction; zero conflicts in valid plans; report differences and means of the three measures with no claimed superiority in advance. Route-based samples use the same S6 data and durations for both. |
| Verification | Analysis and comparative test: both methods on fixed input, recording outputs and formulas. |
| Rationale | Choose the better method for more feasible visits, less wasted time and higher satisfaction of the least satisfied member. |
| Priority | Must |
| Related story or source | US-05, US-06; FR-05.3, FR-06.2, FR-06.6 |

### NFR-07.1: No silent overwrite

| Field | Value |
| --- | --- |
| Type | Data integrity |
| Description | The service SHALL NOT overwrite an incompatible concurrent change without the member knowing. |
| Fit criterion | In 20 tests of two conflicting requests from one version, zero silent overwrites; the accepted version is kept and the conflict shown (test count proposed). |
| Verification | Test: concurrency test and stored version check. |
| Rationale | Keep members' changes, per Phase 2. |
| Priority | Should |
| Related story or source | US-07; FR-07.2 to FR-07.7 |

### NFR-08.1: Single approved active version

| Field | Value |
| --- | --- |
| Type | Reliability |
| Description | The service SHALL NOT activate a replacement version before majority approval, or the creator's approval in a tie. |
| Fit criterion | In rejection, non-approval, majority approval and tie tests, only a majority or the creator's approval in a tie changes the active version; there is always exactly one active version. |
| Verification | Test: state transition test and version check, including the creator's approval and rejection in a tie. |
| Rationale | Prevent two different versions being followed. |
| Priority | Should |
| Related story or source | US-08; FR-08.6 to FR-08.9, FR-08.12; DE-F6 |

### NFR-08.2: S4 unavailability

| Field | Value |
| --- | --- |
| Type | Resilience |
| Description | IF closure notices from S4 cannot be received, THEN the service SHALL state that the freshness of alerts is uncertain. |
| Fit criterion | In a detectable connection cut to S4, the existing version is kept and the uncertain status shown; detection time follows the contract (OQ-N3). |
| Verification | Test: connection cut or failed health check per contract. |
| Rationale | No alert does not mean no danger; new coordination need. |
| Priority | Should |
| Related story or source | US-08; FR-08.1, FR-08.11 |

### NFR-09.1: S5 failure

| Field | Value |
| --- | --- |
| Type | Resilience |
| Description | IF S5 fails, THEN the service SHALL preserve the recorded attendance and single-use permit and keep delivery in the retry queue. |
| Fit criterion | With S5 cut, attendance and permit are kept; after recovery resending starts within 60 s (proposed); zero duplicate attendance or extra permits for the same member and stop; a used permit is never reactivated. |
| Verification | Test: outage, recovery and S2 restart; check queue, uniqueness and use status. |
| Rationale | A review service failure must not lose attendance. |
| Priority | Should |
| Related story or source | US-09; FR-09.3 to FR-09.5, FR-09.9, FR-09.10; DE-F8 |

### NFR-09.2: Minimum access for other services

| Field | Value |
| --- | --- |
| Type | Security / least privilege |
| Description | The service SHALL limit other services' access to trip data to the permitted contract. |
| Fit criterion | S4: only data needed to match trips and alerts. S5: only what is needed to check and consume the permit of that member and stop. S8: only ended trips and confirmed stops per FR-09.8, without attendee identities. Requests without valid identity or outside the contract are rejected; a missing or used permit is rejected; of concurrent requests for one permit at most one is confirmed. |
| Verification | Test: API permission test, repeated and concurrent requests for one permit, inspection of output fields; contract details in OQ-N4. |
| Rationale | Least privilege; service boundary. |
| Priority | Must |
| Related story or source | US-08, US-09; FR-08.11, FR-09.4, FR-09.8, FR-09.9, FR-09.10; DE-F8 |

### NFR-10.1: S8 unavailability

| Field | Value |
| --- | --- |
| Type | Resilience |
| Description | IF S8 does not respond, THEN the service SHALL NOT add Story stops partially. |
| Fit criterion | With S8 cut or no response within 2 s, the trip list is unchanged and a "not done" message appears within 3 s (proposed). |
| Verification | Test: fault test comparing the list before and after. |
| Rationale | Prevent incomplete Story data. |
| Priority | Should |
| Related story or source | US-10; FR-10.4 |


## 7. Cross-service needs

| ID | Provider | Data or capability | When needed | Related to | Behavior when unavailable | In Phase 2 description |
| --- | --- | --- | --- | --- | --- | --- |
| N-01 | S1 | List of suggested places of the area matching the trip destination | When viewing area suggestions | US-03; FR-03.1, FR-03.2; NFR-03.1 | Graceful degradation: on slowness or unavailability S2 shows a suitable message. | Yes |
| N-02 | C1 | Place information and IDs, opening hours and travel times between places | When recording a place and when generating or validating the daily plan | US-03, US-06, US-10; FR-03.4, FR-03.8, FR-06.1, FR-06.3, FR-06.4, FR-06.9; NFR-03.2, NFR-06.2, NFR-06.5 | Fail-closed: without valid place information the place is not recorded; without valid travel time plan generation stops and no new version is recorded. | Yes |
| N-03 | S3 | Event session information and times | When generating and validating the daily plan | US-06; FR-06.5, FR-06.10, FR-06.11, FR-06.13; NFR-06.3, NFR-06.5 | Graceful degradation: the plan is generated without events and the limitation is reported to the user. | Yes |
| N-04 | S4 | Closure notices and alerts (S4 in turn reads planned trip information from S2) | When a notice is received and when trip information is provided for alert matching | US-08; FR-08.1 to FR-08.11; NFR-08.2, NFR-09.2, NFR-06.5 | S2 states that the freshness of alerts is uncertain. A replacement plan is activated only after group approval. | Yes |
| N-05 | S7 | Visiting hours and conditions of historical sites | When generating and validating the daily plan | US-06; FR-06.10, FR-06.11, FR-06.14; NFR-06.3, NFR-06.5 | Graceful degradation: the plan is generated with the affected stops marked. | Yes |
| N-06 | S5 | Place ratings, only for display to users (not used in aggregation); S2 provides single-use review permits and confirms them | When showing a place; after attendance is recorded; when S5 checks a permit | US-09; FR-09.4, FR-09.5, FR-09.9, FR-09.10 | Without ratings only the rating display is removed. If unavailable when providing a permit, attendance is saved and delivery stays in the retry queue. | Yes |
| N-07 | S8 | Stops of published Stories (S2 provides the executed itinerary and confirmed stops) | When adding Story stops and after the trip ends | US-09, US-10; FR-09.8, FR-10.1 to FR-10.6; NFR-06.5, NFR-09.2, NFR-10.1 | No partial stops are added and the trip is unchanged. | Yes |
| N-09 | S6 | Designed walking and cycling routes the trip creator can choose from (preferably near the trip places): ID, name, activity type, estimated time, start and end points, and status | When the creator selects a route and when generating the plan | US-06; FR-06.16, FR-06.17, FR-06.18 | Graceful degradation: the plan is built without the route stop and the user is informed. | Yes |

## 8. Traceability matrix

| Story | Source | Functional requirements | Non-functional requirements | Cross-service needs |
| --- | --- | --- | --- | --- |
| US-01 | User 1; CS-01; Phase 2 description | FR-01.1 to FR-01.4 | NFR-01.1, NFR-02.1 | — |
| US-02 | User 1; CS-01; Phase 2 description | FR-02.1 to FR-02.9 | NFR-02.1, NFR-02.2 | — |
| US-03 | User 1; CS-01; Phase 2 description | FR-03.1 to FR-03.9 | NFR-01.1, NFR-02.1, NFR-02.2, NFR-03.1, NFR-03.2, NFR-06.5 | N-01, N-02 |
| US-04 | User 1; Phase 2 description | FR-04.1 to FR-04.13 | NFR-01.1, NFR-02.1, NFR-02.2 | — |
| US-05 | User 2; Phase 2 description (R&D question) | FR-05.1 to FR-05.7 | NFR-05.2, NFR-06.5, NFR-06.6 | — |
| US-06 | User 1; User 2; CS-01; Phase 2 description | FR-06.1 to FR-06.20 | NFR-06.1, NFR-06.2, NFR-06.3, NFR-06.4, NFR-06.5, NFR-06.6 | N-02, N-03, N-05, N-09 |
| US-07 | User 2; CS-02 | FR-07.1 to FR-07.9 | NFR-01.1, NFR-02.1, NFR-06.4, NFR-07.1 | — |
| US-08 | User 1; User 2; Phase 2 description | FR-08.1 to FR-08.12 | NFR-02.1, NFR-02.2, NFR-06.4, NFR-06.5, NFR-08.1, NFR-08.2, NFR-09.2 | N-04 |
| US-09 | User 2; Phase 2 description | FR-09.1 to FR-09.10 | NFR-02.1, NFR-02.2, NFR-06.5, NFR-09.1, NFR-09.2 | N-06, N-07 |
| US-10 | Phase 2 description | FR-10.1 to FR-10.6 | NFR-06.5, NFR-10.1 | N-02, N-07 |


## 9. Validation

| Check | Item | Problem found | Fix |
| --- | --- | --- | --- |
| Validity | V-01: sources of US-01 to US-09 | The conversations with User 1 and User 2 were held and recorded by the team, and the source of needs attributed to them is stated in US-01 to US-09. | Fixed: conversations with two users were held, an anonymous summary recorded and story sources reviewed. |
| Consistency | V-02: FR-04.5, state model, US-04 | The vote state model trigger "member votes again" could suggest a second vote is accepted, which US-04 rejects. | Fixed: trigger changed to "attempt to vote again (rejected)". |
| Consistency | V-03: FR-07.9, FR-09.7 | The trip transition from "In progress" to "Ended" referred to FR-07.9 (plan finalization) although trip end is defined in FR-09.7. | Fixed: the reference was changed to FR-09.7. |
| Consistency | V-04: FR-05.10, OQ-F3 | FR-05.10 recalculates the group score on every interest change, but OQ-F3 left the choice between immediate and periodic recalculation open. | Open: the team must choose a policy; if immediate, close OQ-F3 and keep FR-05.10, otherwise revise FR-05.10. |
| Consistency | V-05: scenario steps 6 and 7, US-03, US-07, US-08 | The group approval rule and score scale differed between the scenario, stories, requirements and tests. | Fixed: unified; a replacement is approved by majority (AS-F5: more than half) and the score scale is 1 to 5. |
| Completeness | V-06: FR-07.9, OQ-F1 | FR-07.9 sets the trip to "Planned" but there is no separate story for finalizing the plan. | Open: add a story such as US-12 with actor, scenario, exception flow and acceptance criteria, or add finalization criteria to a suitable story and correct the FR-07.9 reference. |
| Completeness | V-07: S6, OQ-N3 | S6 was in the service boundary as a route source, but no functional requirement requested or used its data. | Fixed: S6 is used as an optional route source in US-06 and FR-06.16 to FR-06.18 were defined (DE-F4). |
| Belongs to this service | V-08: FR-03.3, OQ-F10 | The owner of manual place search, S1 or Facilities & Transportation, was unclear. | Fixed: manual place search was removed (FR-03.3, W-12). |
| Completeness | V-09: OQ-F8 | Trip cancellation and removing a place from the list are not covered by stories or the state model. | Open: decide for each whether it is in scope; in-scope items need a story, FR, state transition and test; others must be listed under Won't. |
| Realism | V-10: NFR-01.1, NFR-06.1, OQ-N1, OQ-N2 | The NFR numbers (10 users, p95 1 s, 20 runs, 5 s; timeouts of 2 and 3 s, 5/6 s for the model, 60 s resend) are proposals not yet confirmed against real contracts and environment. | Open: finalize with course capacity and dependent services' contracts, then record in the NFRs and test scenarios. |
| Verifiability | V-11: NFR-06.6, OQ-N6, OQ-F5 | The satisfaction formula, exact definition of wasted time and the data set are not final. | Open: approve formulas, handling of members without preference or visit and the 12 sample trips, then run the comparison on identical input. |
| Belongs to this service | V-12: NFR-02.1, NFR-09.2, OQ-N4 | Contract fields, service identity, owner of user identity, S8 request permission and permission to edit core information and finalize are not defined. | Open: follow up with related teams and the coach; finalize the role matrix and API contract before final implementation. |
| Single behavior | V-13: FR-10.6 | FR-10.6 both shows the added stops and refers to updating the plan by regeneration; unclear whether regeneration is a separate action or automatic. | Needs clarification: if requested separately, keep it as a dependency on US-06; if automatic, define it as a separate testable FR. |

## 10. Assumptions, decisions and open questions

| ID | Type | Description | Related to | Follow-up |
| --- | --- | --- | --- | --- |
| AS-F1 | Assumption | Least misery: a place's score is the lowest interest recorded by members for it. | FR-05.2 | Confirm the direction of the score scale and behaviour without preference. |
| AS-F2 | Assumption | Earlier votes are kept when a vote is extended. | FR-04.9 | Confirm in a team meeting and match with the extension test. |
| AS-F3 | Assumption | When not all places fit, those with lower group score are removed first. | FR-06.12 | Define the tie rule and get team approval. |
| AS-F4 | Assumption | An edit conflict is resolved by the member whose change was rejected. | FR-07.6, FR-07.7 | Confirm the user experience and the behaviour if no choice is made. |
| AS-F5 | Assumption | Majority means more than half of the members who voted by the deadline. | FR-08.7, FR-08.9 | Decided. |
| AS-F6 | Assumption | Attendance is self-declared by the member; no GPS locating. | FR-09.1 | Confirm scope and coordinate with S5. |
| AS-F7 | Assumption | The creator declares the trip end manually; although US-01 now has a start date (DE-F1), automatic ending is undecided. | FR-09.7 | Confirm the permitted role and add a clear acceptance criterion. |
| OQ-F1 | Open question | Is finalizing the plan done by the creator alone or does it need group approval? Should a separate story be added? | FR-07.9 | S2 team, second coach meeting. Answered: the creator's approval is enough. |
| OQ-F2 | Open question | After an invitation expires and the traveller tries to accept, is the creator notified or do members follow up? | FR-02.7 | S2 team, second coach meeting. Answered: follow-up is left to members. |
| OQ-F3 | Open question | Is the group score recalculated immediately on each interest change or at intervals? | FR-05.10 | S2 team, align with FR-05.10. Answered: immediately until the trip starts; interest cannot be changed during the trip. |
| OQ-F4 | Open question | Until when may interests and votes be recorded or edited? Must the last edit time be recorded? | FR-03.7, FR-04.9 | S2 team. Answered: interest editing until the trip start (DE-F5). |
| OQ-F5 | Open question | Exact formula of member satisfaction and number of top places for comparing the two methods? | FR-05.3, NFR-06.6 | S2 team, approve with OQ-N6. Answer: the average of the member's interest in the places selected for the plan. |
| OQ-F6 | Open question | How, and with what weight, is the S5 rating combined with member preferences? | FR-05.9 | S2 and S5 teams. Answered: no combination; S5 ratings are only shown to users; requirements 8, 9 and 10 related to this were removed. |
| OQ-F7 | Open question | On a conflict, does the validator only report or is the plan regenerated? Where does each place's visit duration come from? | FR-06.2, FR-06.8, FR-06.15 | S2 team and the owner of visit duration data. Answered: report only; members set the visit duration. Visit duration is set before generation (FR-06.19). |
| OQ-F8 | Open question | Are trip cancellation and members removing a place from the list in scope this term? | State model; US-02, US-03 | S2 team; if out, record under Won't. Answer: trip cancellation is better to have; place removal is done by editing interests. |
| OQ-F9 | Open question | What happens if a member does not respond in the replacement approval vote, and what is the deadline? (Ties: DE-F6) | FR-08.6 to FR-08.9 | S2 team, align with OQ-N7. Answered: a member who has not responded by the deadline is not counted as a voter; the creator sets the deadline. Majority is counted over the members who voted. |
| OQ-F10 | Open question | Is manual place search in US-03's exception flow owned by S1 or Facilities & Transportation? | FR-03.3 | S1 and Facilities & Transportation teams via the coach. Answered: manual place search is not needed and was removed. |
| OQ-F12 | Open question | What information does S8 need? | FR-09.8 | S2 and S8 teams. Answered: trip information and, per confirmed stop, place, plan, attendance time and number of attendees without identity. |
| OQ-F13 | Open question | How is a route-based place recognized, and does its duration come from S6 or from the creator? | FR-06.16, FR-06.17 | S2 and S6 teams. Answered: the creator decides. To be confirmed: FR-06.17 currently uses the S6 duration. |
| OQ-F14 | Open question | How does the review permit reach S5: does S5 ask S2 when a review is written (proposed) or does S2 send it? How long is it valid? | FR-09.4, FR-09.9 | S2 and S5 teams. Unanswered in the table (DE-F8 records that S5 asks S2). |
| OQ-N1 | Open question | Performance and load thresholds: 10 users, 1 s, 5 s; test environment and real capacity to be set. | NFR-01.1, NFR-06.1 | Open. Reason: two five-person groups and the 8-place sample of US-06; number of runs for a small test. |
| OQ-N2 | Open question | Review the 2 s dependency timeout, 3 s error response, 6/5 s for the model and 60 s resend. | NFR-03.1, NFR-03.2, NFR-06.2, NFR-06.3, NFR-09.1, NFR-10.1, NFR-11.1 | Open. Initial values to avoid unbounded waiting; no contract or real test yet. |
| OQ-N3 | Open question | Method and time to detect an S4 outage and cache validity; owner of general opening hours; behaviour without opening hours needs an FR. | NFR-06.2, NFR-06.3, NFR-06.4, NFR-06.5, NFR-08.2 | Open. The initial boundary left the opening hours owner open; S6 was in the boundary without an explicit FR. |
| OQ-N4 | Open question | Contract fields, service identity, S8 request permission and owner of user identity; align permission to edit core information and finalize with the FRs. | NFR-02.1, NFR-09.2 | Open. Least privilege; service boundary. |
| OQ-N5 | Open question | Approve the 30/180-day retention, trips without an end, backup period and effect of deletion on S5/S8. | NFR-02.2 | Open. Temporary proposal to leave time for post-trip use; the sources give no final policy. |
| OQ-N6 | Open question | Approve the satisfaction and wasted time formulas and the set of 12 trips. | NFR-05.2, NFR-06.6 | Open. Proposal: a member's satisfaction is the average of their declared scores for valid visited stops with a recorded preference, reporting the minimum among members with preferences and missing data separately; wasted time is total waiting plus travel (reported separately). |
| OQ-N7 | Open question | Align the scenario with the stories and FRs. | NFR-07.1, NFR-08.1, NFR-06.6 | Resolved: scenario steps 6 and 7 aligned with US-07 and US-08 (majority approval, not unanimity) and the 1–5 score of US-03 applied. |
| OQ-N8 | Open question | Final approval of the Won't list (W-01 to W-08), the 20 concurrency tests and 10 explanations with two reviewers. | NFR-07.1, NFR-11.2 | Open. Small scale feasible for the course. Trip cancellation is still open; invitation rejection is in scope (DE-F2). |
| DE-F1 | Decision | The trip start date is an input of US-01; trip dates are computed from start date and duration. | FR-01.1, FR-01.4, FR-06.13, FR-06.14 | Needed to get events, alerts and visiting conditions from other services by date. |
| DE-F2 | Decision | A traveller can accept or reject an invitation; an unanswered invitation expires. | FR-02.3, FR-02.5, FR-02.6, FR-02.9 | Added after the second coach meeting. |
| DE-F3 | Decision | No notification is sent to the creator about an attempt to accept an expired invitation. | FR-02.7 (removed), W-10 | Team decision: the creator sends a new invitation if needed. |
| DE-F4 | Decision | S6 is an optional source of walking and cycling routes in plan generation; without it the plan is built without route information. | FR-06.16 to FR-06.18, N-09 | Per the Phase 2 description and scenario step 4 (if needed). |
| DE-F5 | Decision | A vote deadline is at most one day before the trip starts; interest may be edited until the start date. | FR-03.7, FR-04.1, FR-04.2, FR-04.9 | Scores are fixed before the plan is built and executed; interests do not change after the trip starts. |
| DE-F6 | Decision | In a tie (US-04 vote and US-08 replacement approval) the creator gives the final approval. | FR-04.11, FR-04.12, FR-08.12 | Team decision: no extra vote is held. |
| DE-F7 | Decision | The creator does not withdraw a sent invitation; it is only accepted, rejected or expires. | FR-02.3, FR-02.5, W-11 | Team decision, complementing DE-F2. |
| DE-F8 | Decision | S2 only issues a single-use review permit; the review is recorded in S5. | FR-09.4, FR-09.9, FR-09.10 | S5 asks S2 whether a permit exists when a review is written. |

## 11. Change history

| Version | Change | Reason |
| --- | --- | --- |
| 1.0 | Baseline from the Phase 3 document | — |
| 1.1 | Replacement majority counted over voters at the deadline (FR-08.7, FR-08.9, FR-08.12, AS-F5); visit duration and route selection defined (FR-06.16, FR-06.19, FR-06.20) | Remove inconsistencies in US-06 and US-08 |