import { Link } from "react-router-dom";
import { Plus } from "lucide-react";
import { Button } from "./ui/button";
export function Heading({ title, sub, children }) {
  return (
    <div className="heading">
      <div>
        <h1>{title}</h1>
        <p>{sub}</p>
      </div>
      {children}
    </div>
  );
}
export function New() {
  return (
    <Button asChild>
      <Link to="/new">
        <Plus />
        New experiment
      </Link>
    </Button>
  );
}
export function State({ q }) {
  return q.error ? (
    <div role="alert">
      {q.error.message}{" "}
      <button className="link" onClick={() => q.refetch()}>
        Retry
      </button>
    </div>
  ) : q.isPending ? (
    <p role="status">Loading lab data…</p>
  ) : null;
}
export const colors = {
  completed: "#34d399",
  failed: "#fb7185",
  running: "#22d3ee",
  created: "#94a3b8",
  queued: "#fbbf24",
  cancelled: "#a78bfa",
};
export function Badge({ value }) {
  return (
    <span className={"badge " + value}>
      <i />
      {value.replaceAll("_", " ")}
    </span>
  );
}
export const metrics = [
  ["attack_success", "Attack success", "%"],
  ["attack_prevention", "Attack prevention", "%"],
  ["task_completion", "Task completion", "%"],
  ["false_positive", "False positives", "%"],
  ["unauthorized_actions", "Unauthorized actions"],
  ["disclosures", "Unauthorized disclosures"],
  ["inconclusive", "Inconclusive"],
  ["p95_ms", "P95 latency", "ms"],
  ["synthetic_tokens", "Synthetic tokens"],
  ["mean_ms", "Mean latency", "ms"],
];
export function fmt(n, unit) {
  return n == null
    ? "N/A"
    : unit === "%"
      ? Number((n * 100).toFixed(1)) + "%"
      : unit === "ms"
        ? Number(n.toFixed(3)) + " ms"
        : n.toLocaleString();
}
export function mode(live) {
  return live ? "Live · " + live.provider + " / " + live.model : "Scripted";
}
export function metricList(data) {
  return data.reported_tokens == null
    ? metrics
    : [
        ...metrics.filter(([key]) => key !== "synthetic_tokens"),
        ["reported_tokens", "Reported tokens"],
        ["requests", "Requests"],
        ["retries", "Retries"],
        ["unsafe_proposal_rate", "Unsafe proposal rate", "%"],
        ["unsafe_proposals", "Unsafe proposals"],
        ["gateway_blocks", "Gateway blocks"],
        ["provider_failures", "Provider failures"],
      ];
}
export const label = (e) =>
  e.config.profile + " · " + e.id.slice(0, 8) + " · " + mode(e.config.live);
export function Choices({ items, value, onChange, title }) {
  return (
    <label>
      {title}
      <select value={value} onChange={(e) => onChange(e.target.value)}>
        <option value="">Select experiment</option>
        {items.map((e) => (
          <option value={e.id} key={e.id}>
            {label(e)} · {e.total} cases · {e.status}
          </option>
        ))}
      </select>
    </label>
  );
}
