## Methodology (MVP)

This project produces weekly indices for storage utilization proxies, exports, congestion, and floating storage using public data sources. Indices are normalized to 0–100 for comparability and combined into a composite tightness index.

### Storage utilization proxy

- Weekly change detection from Sentinel-1/2 composites.
- 3-class heuristic (fill/drain/stable) mapped to a 0–100 index.

### Exports proxy

- Aggregate AIS departures by vessel class.
- Multiply by capacity estimates and normalize to baseline.

### Congestion proxy

- Anchored count × median dwell time.

### Floating storage proxy

- Count of tankers loitering beyond threshold duration.

### Composite tightness

- Weighted combination of storage, congestion, floating, and exports.
