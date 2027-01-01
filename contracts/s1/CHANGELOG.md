# S1 Contract Changelog

## 0.1.0

First draft. Not agreed yet.

- No cache and no copies of other services' data: places, boundaries, layer data and historical names are read from their owners on each request.

- `listRecommendedPlaces` and `searchRegions`: recommended places of a destination (`S2:N-01`).
- `listLayers`, `getMapFeatures` (GeoJSON) and `publishContentEvent`: map layers and indexing of published stories (`S8B:N-06`).
- `search`: unified search for the user interfaces of other services (`S1:US-12`).
- `registerLayer`, `getLayer`, `updateLayerContract`, `deleteLayer` and the `fetchLayerData` webhook: layer registry for layer owners (`S1:US-06` to `S1:US-08`).
