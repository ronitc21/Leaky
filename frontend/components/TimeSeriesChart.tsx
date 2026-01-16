import {
  Area,
  AreaChart,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

type SeriesPoint = {
  week: string;
  value?: number;
  conf_lo?: number;
  conf_hi?: number;
};

type TimeSeriesChartProps = {
  data: SeriesPoint[];
};

export default function TimeSeriesChart({ data }: TimeSeriesChartProps) {
  return (
    <ResponsiveContainer width="100%" height={280}>
      <AreaChart data={data}>
        <XAxis dataKey="week" tick={{ fill: "#9aa3b2" }} />
        <YAxis tick={{ fill: "#9aa3b2" }} />
        <Tooltip />
        <Area
          type="monotone"
          dataKey="conf_hi"
          stroke="none"
          fill="#1d2433"
          fillOpacity={0.6}
        />
        <Area
          type="monotone"
          dataKey="conf_lo"
          stroke="none"
          fill="#0b0e12"
          fillOpacity={1}
        />
        <Line type="monotone" dataKey="value" stroke="#4da3ff" strokeWidth={2} />
      </AreaChart>
    </ResponsiveContainer>
  );
}
