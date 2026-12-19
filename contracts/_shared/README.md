# Shared contract parts

Parts that every contract uses in the same way. The course staff maintain them; team contracts refer to them with `$ref` instead of defining their own.

| File | Contents |
| --- | --- |
| [`components.yaml`](components.yaml) | Login, lists, error responses and map coordinates |
| [`example.openapi.yaml`](example.openapi.yaml) | A complete contract of LF (local foods), the made-up service of the course documents |

The example is not one of the course services. Copy its structure, not its content.

## Referring to a shared part

A team contract is `contracts/<folder>/openapi.yaml`, so the path to a shared part starts with `../_shared/`:

```yaml
responses:
  "404":
    $ref: "../_shared/components.yaml#/components/responses/NotFound"
```

## Rules

These follow what Django REST Framework does by default, so a Django service meets them without extra work.

| Topic | Rule |
| --- | --- |
| Login | An operation that needs a signed-in user has `security: [{bearerAuth: []}]`. |
| Lists | A list takes the `page` and `page_size` parameters and returns `count`, `next`, `previous` and `results` (`Page`). |
| Errors | Invalid input returns `400` with each field and its messages (`BadRequest`). Other errors return `{"detail": "..."}` (`Unauthorized`, `Forbidden`, `NotFound`). |
| Dates and times | A moment is a `date-time` such as `2027-01-04T10:00:00+03:30`, and a day is a `date` such as `2027-01-04`. |
| Locations | `GeoPoint`, `GeoLineString` or `GeoPolygon` (GeoJSON), with coordinates in `[longitude, latitude]` order. |
| Data of another service | Only its ID, such as `place_id` for a C1 place. The data itself is read from that service. |
| Names | Paths are lowercase with hyphens (`/heritage-sites`), field names are `snake_case`. |

## Notifying other services

When a consumer needs to know about a change, such as a newly published item, the provider sends it a `POST` with a JSON body. The two teams agree on the body and the address in the request issue, and the provider describes it under `webhooks` in its contract. See `foodPublished` in the example.
