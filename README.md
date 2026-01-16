# oil-supply-osint

Open-source pipeline and website for retail-grade oil indicators derived from public data. The MVP focuses on Cushing and publishes weekly indices with confidence bands and validation.

## Quick start

1. Copy env template:
   - `cp .env.example .env`
2. Start services:
   - `docker compose up --build`
3. API will run at `http://localhost:8000`
4. Frontend will run at `http://localhost:3000`

## Data sources (MVP)

- Sentinel-1 and Sentinel-2 public datasets (weekly composites)
- Public/free-tier AIS feeds (aggregated metrics only)
- EIA weekly inventory series for validation (US)

## Notes

- This project publishes indices and proxies, not exact tank volumes.
- AIS licensing varies; keep only aggregated counts if in doubt.
