import Link from "next/link";

export default function MethodologyPage() {
  return (
    <div className="container">
      <Link href="/">← Back</Link>
      <h1>Methodology</h1>
      <p className="muted">
        Weekly indices combine storage change proxies with AIS-derived exports,
        congestion, and floating storage signals.
      </p>
    </div>
  );
}
