import useSWR from "swr";
import Link from "next/link";
import { fetcher } from "../lib/api";

type ValidationScore = {
  metric_name: string;
  corr?: number;
  dir_acc?: number;
  mae?: number;
  coverage?: number;
  best_lag?: number;
};

type ValidationResponse = {
  scope: string;
  scope_id: string;
  model_version: string;
  created_at: string;
  scores: ValidationScore[];
};

export default function ValidationPage() {
  const { data, error } = useSWR<ValidationResponse>(
    "/v1/validation?scope=hub&id=cushing",
    fetcher
  );

  return (
    <div className="container">
      <Link href="/">← Back</Link>
      <h1>Validation</h1>
      {error && <p className="muted">Failed to load validation.</p>}
      {!data && !error && <p className="muted">Loading validation...</p>}
      {data && (
        <div className="card">
          <p className="muted">
            Model: {data.model_version} · Run:{" "}
            {new Date(data.created_at).toLocaleDateString()}
          </p>
          {data.scores.map((score) => (
            <div key={score.metric_name} style={{ marginBottom: "8px" }}>
              <strong>{score.metric_name}</strong>
              <p className="muted">
                Corr: {score.corr?.toFixed(2) ?? "—"} · Dir Acc:{" "}
                {score.dir_acc?.toFixed(2) ?? "—"} · MAE:{" "}
                {score.mae?.toFixed(2) ?? "—"} · Lag: {score.best_lag ?? "—"}
              </p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
