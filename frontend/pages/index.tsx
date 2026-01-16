import useSWR from "swr";
import Link from "next/link";
import MapView from "../components/MapView";
import { fetcher } from "../lib/api";

type OverviewItem = {
  hub_id: string;
  name: string;
  region?: string;
  tightness_idx?: number;
  storage_idx?: number;
  exports_idx?: number;
  congestion_idx?: number;
  floating_idx?: number;
  quality_score?: number;
  week?: string;
};

type OverviewResponse = {
  last_observed_at?: string;
  hubs: OverviewItem[];
};

export default function Home() {
  const { data, error } = useSWR<OverviewResponse>("/v1/overview", fetcher);

  return (
    <div className="container">
      <h1>Global Overview</h1>
      <p className="muted">Weekly retail-grade oil indicators from public data.</p>

      <div className="card" style={{ marginBottom: "16px" }}>
        <MapView />
      </div>

      {error && <p className="muted">Failed to load overview.</p>}
      {!data && !error && <p className="muted">Loading overview...</p>}

      <div className="card-grid">
        {data?.hubs?.map((hub) => (
          <div className="card" key={hub.hub_id}>
            <h3>{hub.name}</h3>
            <p className="muted">Region: {hub.region}</p>
            <p>Tightness: {hub.tightness_idx?.toFixed(1) ?? "—"}</p>
            <p>Storage: {hub.storage_idx?.toFixed(1) ?? "—"}</p>
            <p>Quality: {hub.quality_score?.toFixed(2) ?? "—"}</p>
            <Link href={`/hub/${hub.hub_id}`}>View hub</Link>
          </div>
        ))}
      </div>
    </div>
  );
}
