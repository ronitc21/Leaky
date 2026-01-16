import { useRouter } from "next/router";
import useSWR from "swr";
import Link from "next/link";
import TimeSeriesChart from "../../components/TimeSeriesChart";
import { fetcher } from "../../lib/api";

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

export default function RegionPage() {
  const router = useRouter();
  const regionId = router.query.id as string | undefined;
  const { data } = useSWR<MetricsResponse>(
    regionId ? `/v1/metrics?scope=region&id=${regionId}&metric=tightness_idx` : null,
    fetcher
  );

  return (
    <div className="container">
      <Link href="/">← Back</Link>
      <h1>Region: {regionId}</h1>
      <div className="card">
        <h3>Tightness index</h3>
        <TimeSeriesChart data={data?.points ?? []} />
      </div>
    </div>
  );
}
