# S3 contract changelog

## 0.2.0

- `listSessions`: new `category` filter; time and place of nature events (S4:N-03)
- Review permit: new `place_id` claim; verification with `listReviewPermitKeys` (S5B:N-02)
- `getOrganizer`, `listOrganizerSessions`: approval status, programs and sessions (S5B:N-08)
- Webhooks `sessionCancelled` and `sessionRescheduled` (S5B:N-08)
- Replaced the sample permit token with a placeholder (review finding)

## 0.1.0

First draft.

- `listSessions`, `getSession`: event sessions and their times (S2:N-03)
- `getMyReviewPermit`, `listReviewPermitKeys`: signed review permit and public key (S5A:N-03)
- `getProgram` and the `organizer_id` claim: organizer of a program (S5A:N-04)
- `getProgram`: existence of a program ID (S5A:N-08)