# Shared contract components

The parts that every contract uses in the same way. The course staff maintain them; team contracts reference them with `$ref` and do not define their own versions.

| File | Contents |
| --- | --- |
| [`components.yaml`](components.yaml) | Login token, error responses, list pagination and map coordinates |
| [`events.yaml`](events.yaml) | Event envelope and the `POST /events` endpoint that receives events |
| [`example.openapi.yaml`](example.openapi.yaml) | A complete contract of LF (local foods), the fictional service of the course documents |

The example is not one of the course services. Copy its structure, not its content. Run it as a mock with `python scripts/se.py mock <folder> --spec contracts/_shared/example.openapi.yaml`.

## Referencing a shared part

A team contract is `contracts/<folder>/openapi.yaml`, so the path to a shared part starts with `../_shared/`:

```yaml
responses:
  "404":
    $ref: "../_shared/components.yaml#/components/responses/NotFound"
```

## Rules

| Topic | Rule | Based on |
| --- | --- | --- |
| Errors | Every error response is `application/problem+json` with the `Problem` schema. Use the shared response that fits: `BadRequest`, `Unauthorized`, `Forbidden`, `NotFound`, `Conflict`, `UnprocessableContent`, `InternalError`, `ServiceUnavailable`. `type` is `about:blank` unless consumers must tell apart two errors with the same status; the contract then defines a `type` URI for each, such as `urn:se1:s3:session-full`. | RFC 9457 |
| Login | An operation that needs a signed-in user has `security: [{bearerAuth: []}]`. The user ID is the `sub` claim of the token. | RFC 6750, RFC 7519 |
| Lists | A list operation takes the `page` and `page_size` parameters and returns the `Page` envelope (`count`, `next`, `previous`, `results`). | Django REST Framework `PageNumberPagination` |
| Dates and times | A moment is a `date-time` with its UTC offset and a calendar day is a `date`. Field names end in `_at` and `_date`. | RFC 3339 |
| Locations | `GeoPoint`, `GeoLineString` and `GeoPolygon`, with coordinates in `[longitude, latitude]` order. | RFC 7946 (GeoJSON) |
| Data of another service | Only its ID, in a field named after the entity, such as `place_id` for a C1 place. The field description names the owning service; the data itself is read from that service. | Database per service |
| Names | Paths are lowercase plural nouns with hyphens (`/heritage-sites/{site_id}`), fields are `snake_case` and `operationId` is `lowerCamelCase`. | Python and Django naming |
| Versions | `info.version` is a semantic version, such as `0.9.0`. | Semantic Versioning |

CI lints every contract with the rules in [`../.spectral.yaml`](../.spectral.yaml). An invalid file blocks the merge; the naming and version rules above are reported as warnings.

## Events

A provider publishes an event when its data changes in a way other services need to know about.

1. The provider describes each event under `webhooks` in its contract. The key is the event type, written `<team>.<entity>.<event>` in the past tense, such as `lf.food.published`. The body is a `CloudEvent` whose `data` the provider defines; see `FoodPublishedEvent` in the example.
2. The provider sends each event as an HTTP `POST`, with content type `application/cloudevents+json`, to `/events` of every team listed for that event in its `consumers.yaml`. `source` is the provider's folder, such as `/lf`, and `id` is unique for each event.
3. A consumer serves `POST /events` as described in [`events.yaml`](events.yaml) and answers `202` once the event is stored. If the provider gets no `2xx` answer, it sends the event again, so a consumer ignores an event whose `source` and `id` it has already processed.
