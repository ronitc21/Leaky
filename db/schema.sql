CREATE EXTENSION IF NOT EXISTS postgis;

CREATE TABLE IF NOT EXISTS hubs (
  hub_id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  country TEXT,
  region TEXT,
  geom GEOMETRY(MultiPolygon, 4326),
  hub_type TEXT,
  capacity_bbl NUMERIC
);

CREATE TABLE IF NOT EXISTS hub_rois (
  hub_id TEXT PRIMARY KEY REFERENCES hubs(hub_id) ON DELETE CASCADE,
  roi_geom GEOMETRY(MultiPolygon, 4326),
  anchorage_geom GEOMETRY(MultiPolygon, 4326),
  updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS observations (
  obs_id BIGSERIAL PRIMARY KEY,
  hub_id TEXT REFERENCES hubs(hub_id) ON DELETE CASCADE,
  ts DATE NOT NULL,
  source TEXT NOT NULL,
  asset_uri TEXT,
  cloud_frac NUMERIC,
  quality NUMERIC
);

CREATE TABLE IF NOT EXISTS metrics_weekly (
  hub_id TEXT REFERENCES hubs(hub_id) ON DELETE CASCADE,
  week DATE NOT NULL,
  storage_idx NUMERIC,
  exports_idx NUMERIC,
  congestion_idx NUMERIC,
  floating_idx NUMERIC,
  tightness_idx NUMERIC,
  conf_lo NUMERIC,
  conf_hi NUMERIC,
  quality_score NUMERIC,
  model_version TEXT,
  last_observed_at TIMESTAMPTZ,
  PRIMARY KEY (hub_id, week)
);

CREATE TABLE IF NOT EXISTS eia_weekly (
  series_id TEXT NOT NULL,
  week DATE NOT NULL,
  value NUMERIC,
  units TEXT,
  PRIMARY KEY (series_id, week)
);

CREATE TABLE IF NOT EXISTS validation_runs (
  run_id BIGSERIAL PRIMARY KEY,
  model_version TEXT NOT NULL,
  created_at TIMESTAMPTZ DEFAULT NOW(),
  notes TEXT
);

CREATE TABLE IF NOT EXISTS validation_results (
  run_id BIGINT REFERENCES validation_runs(run_id) ON DELETE CASCADE,
  scope TEXT NOT NULL,
  scope_id TEXT NOT NULL,
  metric_name TEXT NOT NULL,
  corr NUMERIC,
  dir_acc NUMERIC,
  mae NUMERIC,
  coverage NUMERIC,
  best_lag INTEGER,
  PRIMARY KEY (run_id, scope, scope_id, metric_name)
);

CREATE INDEX IF NOT EXISTS hubs_geom_gix ON hubs USING GIST (geom);
CREATE INDEX IF NOT EXISTS hub_rois_roi_gix ON hub_rois USING GIST (roi_geom);
CREATE INDEX IF NOT EXISTS hub_rois_anchorage_gix ON hub_rois USING GIST (anchorage_geom);
CREATE INDEX IF NOT EXISTS metrics_weekly_week_idx ON metrics_weekly (week);
