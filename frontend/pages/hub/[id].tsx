import { useRouter } from "next/router";
import useSWR from "swr";
import Link from "next/link";
import MapView from "../../components/MapView";
import TimeSeriesChart from "../../components/TimeSeriesChart";
import { fetcher } from "../../lib/api";

type HubDetail = {
  hub: {
    hub_id: string;
    name: string;
    country?: string;
    region?: string;
    hub_type?: string;
    capacity_bbl?: number;
  };
  latest?: {
    week?: string;
    tightness_idx?: number;
    storage_idx?: number;
    exports_idx?: number;
    congestion_idx?: number;
    floating_idx?: number;
    quality_score?: number;
  };
};

type MetricsResponse = {
  hub_id: string;
  metric: string;
  points: {
    week: string;
    value?: number;
    conf_lo?: number;
    conf_hi?: number;
  }[];
};

export default function HubDetailPage() {
  const router = useRouter();
  const hubId = router.query.id as string | undefined;

  const { data: hubData } = useSWR<HubDetail>(
    hubId ? `/v1/hubs/${hubId}` : null,
    fetcher
  );
  const { data: metricsData } = useSWR<MetricsResponse>(
    hubId ? `/v1/metrics?scope=hub&id=${hubId}&metric=tightness_idx` : null,
    fetcher
  );

  return (
    <div className="container">
      <Link href="/">← Back</Link>
      <h1>{hubData?.hub.name ?? "Hub"}</h1>
      <p className="muted">{hubData?.hub.region}</p>

      <div className="card" style={{ marginBottom: "16px" }}>
        <MapView />
      </div>

      <div className="card" style={{ marginBottom: "16px" }}>
        <h3>Latest metrics</h3>
        <p>Tightness: {hubData?.latest?.tightness_idx?.toFixed(1) ?? "—"}</p>
        <p>Storage: {hubData?.latest?.storage_idx?.toFixed(1) ?? "—"}</p>
        <p>Exports: {hubData?.latest?.exports_idx?.toFixed(1) ?? "—"}</p>
        <p>Quality: {hubData?.latest?.quality_score?.toFixed(2) ?? "—"}</p>
      </div>

      <div className="card">
        <h3>Tightness index</h3>
        <TimeSeriesChart data={metricsData?.points ?? []} />
      </div>
    </div>
  );
}
