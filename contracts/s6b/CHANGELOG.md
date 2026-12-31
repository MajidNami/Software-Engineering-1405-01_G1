# S6B contract changelog

## 0.1.0

- First draft: `getRoute`, `listPublicRoutes`, `getElevations` and the `publicRouteChanged` and `routeStatusChanged` webhooks.
- Based on the Phase 3 commitments `US-10` to `US-14`.

### Needs covered by this version

Known needs are listed in `consumers.yaml`. Status in this version:

- `S8A:N-10` and `S8B:N-08` (route summary by id): covered by `getRoute`.
- `S2:N-09` (list of routes to choose for a trip): partly covered by `listPublicRoutes`; listing a user's own saved routes is planned for 0.2.0.
- `S8A:N-08` and `S8B:N-08` (change and deletion events): not covered yet; planned for 0.2.0 after agreement with S8A and S8B in the forum.
- Needs from S1 and S4 are not received yet.
