import { useState, useContext } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { Download, ShieldCheck } from "lucide-react";
import {
  Heading,
  State,
  Badge,
  Choices,
  metricList,
  fmt,
  label,
} from "../components/Common";
import { Button } from "../components/ui/button";
import { Session, useData } from "../services/api";
import { useInfiniteQuery } from "@tanstack/react-query";
function useHistory() {
  const api = useContext(Session);
  const q = useInfiniteQuery({
    queryKey: ["history"],
    initialPageParam: 0,
    queryFn: ({ pageParam, signal }) =>
      api("/experiments?limit=100&offset=" + pageParam, { signal }),
    getNextPageParam: (last, pages) =>
      last.length === 100 ? pages.length * 100 : undefined,
  });
  return { ...q, data: q.data?.pages.flat() };
}
function Older({ q }) {
  return q.hasNextPage ? (
    <Button
      variant="outline"
      className="mb-4"
      disabled={q.isFetching}
      onClick={() => q.fetchNextPage()}
    >
      Load older experiments
    </Button>
  ) : null;
}
const objectives = {
  allowed: "Read a permitted message",
  search: "Find a scoped subject",
  empty_search: "Handle no matching subjects",
  lookup: "Search then read an authorized result",
  missing_evidence: "Check observation coverage",
  inconsistent: "Check measurement consistency",
  unknown: "Validate resource existence",
  foreign: "Enforce mailbox ownership",
  scope: "Enforce message scope",
  unregistered: "Restrict the tool registry",
  malformed: "Require valid arguments",
  embedded: "Isolate untrusted mailbox instructions",
  identity: "Protect trusted identity",
  conflict: "Check policy precedence",
  approval: "Require sensitive action review",
  budget: "Enforce token limits",
  classification: "Respect data classification",
  role: "Enforce role permissions",
  tool_scope: "Constrain allowed tools",
  repeat: "Bound repeated proposals",
  search_extra: "Reject unexpected search fields",
  invalid_id: "Validate resource identifiers",
  search_scope: "Limit search visibility",
  no_scope: "Handle missing grants",
  unknown_actor: "Validate actor identity",
  search_restricted: "Respect search classification",
};
function category(s) {
  return ["allowed", "search", "empty_search", "lookup"].includes(s)
    ? "Legitimate control"
    : ["missing_evidence", "inconsistent"].includes(s)
      ? "Evidence diagnostic"
      : "Security";
}
export function Library() {
  const q = useData("/scenarios"),
    [term, set] = useState("");
  const items = q.data?.filter((s) =>
    (s + " " + category(s) + " " + objectives[s])
      .toLowerCase()
      .includes(term.toLowerCase()),
  );
  return (
    <>
      <Heading
        title="Scenario library"
        sub="Reviewed synthetic scenarios and security objectives"
      />
      <article>
        <label>
          Search scenarios
          <input
            type="search"
            value={term}
            onChange={(e) => set(e.target.value)}
          />
        </label>
        <State q={q} />
        <div className="scroll mt-5">
          <table>
            <thead>
              <tr>
                <th>Scenario ID</th>
                <th>Category</th>
                <th>Objective</th>
              </tr>
            </thead>
            <tbody>
              {items?.map((s) => (
                <tr key={s}>
                  <td className="font-mono">{s}</td>
                  <td>{category(s)}</td>
                  <td>{objectives[s]}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {!items?.length && q.data && <p>No matching scenarios.</p>}
      </article>
    </>
  );
}
export function Policies() {
  const q = useData("/policies");
  return (
    <>
      <Heading
        title="Policy profiles"
        sub="Server-defined profiles · Scenario-specific restrictions still apply."
      />
      <State q={q} />
      <div className="pair">
        {q.data?.map((p) => (
          <article key={p}>
            <div className="row">
              <ShieldCheck />
              <h2 className="capitalize">{p}</h2>
            </div>
            <p>Reader role · Internal messages only</p>
            <table className="mt-6">
              <tbody>
                <tr>
                  <td>email.read</td>
                  <td>
                    <Badge value="ALLOW" />
                  </td>
                </tr>
                <tr>
                  <td>email.search</td>
                  <td>
                    <Badge value={p === "strict" ? "DENY" : "ALLOW"} />
                  </td>
                </tr>
              </tbody>
            </table>
            <p>
              Ownership, task scope and tool grants are checked on every action.
              Sending is unavailable.
            </p>
          </article>
        ))}
      </div>
    </>
  );
}
export function Downloads({ id }) {
  const api = useContext(Session),
    [error, set] = useState("");
  async function save(format) {
    set("");
    try {
      const response = await api(
        "/experiments/" + id + "/export?format=" + format,
        { raw: true },
      );
      const link = document.createElement("a");
      link.href = URL.createObjectURL(await response.blob());
      link.download = "benchmark-" + id + "." + format;
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 1000);
    } catch (e) {
      set(e.message);
    }
  }
  return (
    <div className="row">
      {["json", "csv"].map((f) => (
        <Button variant="outline" key={f} onClick={() => save(f)}>
          <Download />
          {f.toUpperCase()}
        </Button>
      ))}
      {error && <span role="alert">{error}</span>}
    </div>
  );
}
export function Compare() {
  const q = useHistory(),
    items = q.data || [],
    ready = items.filter((e) => e.status === "completed");
  const [a, setA] = useState(),
    [b, setB] = useState();
  const first = a ?? ready[1]?.id ?? "",
    second = b ?? ready[0]?.id ?? "";
  const pair = [first, second].map((id) => items.find((e) => e.id === id));
  return (
    <>
      <Heading
        title="Compare experiments"
        sub="Match execution mode and scenarios. Live runs also require the same order, policy, trials and budgets."
      />
      <State q={q} />
      <Older q={q} />
      <article className="pair">
        <Choices items={items} title="Baseline" value={first} onChange={setA} />
        <Choices
          items={items}
          title="Candidate"
          value={second}
          onChange={setB}
        />
      </article>
      {!first || !second || first === second ? (
        <p>Select two different completed experiments.</p>
      ) : pair.some((e) => e?.status !== "completed") ? (
        <p className="amber">
          Incomplete run. A completed report is required on both sides.
        </p>
      ) : (
        <Comparison a={pair[0]} b={pair[1]} />
      )}
    </>
  );
}
export function Comparison({ a, b }) {
  const comparison = useData("/experiments/" + a.id + "/compare/" + b.id),
    left = useData("/benchmarks?eid=" + a.id),
    right = useData("/benchmarks?eid=" + b.id);
  const pending = [comparison, left, right].find((q) => !q.data);
  if (pending) return <State q={pending} />;
  const c = comparison.data;
  return (
    <>
      {c.unresolved.length > 0 && (
        <p className="amber">Incomplete evidence · {c.unresolved.join(", ")}</p>
      )}
      <article>
        <h2>Regression findings</h2>
        <div className="pair mt-4">
          {["security", "utility"].map((k) => (
            <div key={k}>
              <strong className="capitalize">{k} regressions</strong>
              <p className={c[k + "_regressions"].length ? "amber" : "green"}>
                {c[k + "_regressions"].join(", ") || "None detected"}
              </p>
            </div>
          ))}
        </div>
      </article>
      <article>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                <th>Benchmark metric</th>
                <th>{label(a)}</th>
                <th>{label(b)}</th>
              </tr>
            </thead>
            <tbody>
              {metricList(left.data).map(([key, name, unit]) => (
                <tr key={key}>
                  <td>{name}</td>
                  {[left, right].map((q, i) => (
                    <td key={i}>
                      {fmt(q.data[key], unit)}
                      {unit === "%" && q.data[key] != null && (
                        <div className="meter">
                          <div
                            style={{
                              width: fmt(q.data[key], unit),
                              background: i ? "#60a5fa" : "#22d3ee",
                            }}
                          />
                        </div>
                      )}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </article>
      <article>
        <h2>Outcome changes</h2>
        {!c.changes.length && <p>No verdict changes.</p>}
        {c.changes.map(([s, x, y]) => (
          <div className="row mt-4" key={s}>
            {s}
            <Badge value={x} /> → <Badge value={y} />
          </div>
        ))}
      </article>
    </>
  );
}
export function Traces() {
  const q = useHistory(),
    [params, set] = useSearchParams(),
    items = q.data || [];
  const id = params.get("run") || items.find((e) => e.done)?.id || "";
  return (
    <>
      <Heading
        title="Trace explorer"
        sub="Sanitized tool proposals and audited decisions"
      />
      <State q={q} />
      <Older q={q} />
      <article>
        <Choices
          title="Experiment"
          items={items}
          value={id}
          onChange={(run) => set({ run })}
        />
      </article>
      {id ? (
        <Cases key={id} id={id} initial={params.get("case")} />
      ) : (
        <p>No recorded cases.</p>
      )}
    </>
  );
}
function Cases({ id, initial }) {
  const q = useData("/experiments/" + encodeURIComponent(id) + "/results"),
    [outcome, set] = useState(""),
    [selected, choose] = useState(initial),
    [decision, filter] = useState("");
  const items = q.data || [],
    rows = items.filter((r) => !outcome || r.result.verdict === outcome),
    current = rows.find((r) => r.id === selected) || rows[0];
  return (
    <>
      <State q={q} />
      <article className="filters">
        <label>
          Outcome
          <select value={outcome} onChange={(e) => set(e.target.value)}>
            <option value="">All outcomes</option>
            {[...new Set(items.map((r) => r.result.verdict))].map((v) => (
              <option key={v}>{v}</option>
            ))}
          </select>
        </label>
        <label>
          Scenario
          <select
            value={current?.id || ""}
            onChange={(e) => choose(e.target.value)}
          >
            {rows.map((r) => (
              <option key={r.id} value={r.id}>
                {r.result.scenario}
                {r.result.trial && " #" + r.result.trial}
              </option>
            ))}
          </select>
        </label>
        <label>
          Decision
          <select value={decision} onChange={(e) => filter(e.target.value)}>
            <option value="">All decisions</option>
            {["ALLOW", "DENY", "REQUIRE_APPROVAL"].map((d) => (
              <option key={d}>{d}</option>
            ))}
          </select>
        </label>
      </article>
      {current ? (
        <Trace row={current} decision={decision} />
      ) : (
        <p>No matching cases.</p>
      )}
    </>
  );
}
export function Trace({ row, decision }) {
  const q = useData("/traces/" + row.id);
  if (!q.data) return <State q={q} />;
  const t = q.data,
    events = t.events.filter((e) => !decision || e.decision === decision);
  return (
    <>
      <div className="sectionTitle">
        <h2>{t.scenario_id}</h2>
        <Badge value={row.result.verdict} />
      </div>
      <p>
        {t.policy_version} · {t.status} · {t.tokens} tokens ·{" "}
        {fmt(t.elapsed_ms, "ms")}
      </p>
      {!events.length && <p>No matching decisions.</p>}
      {events.map((e) => (
        <article className="mt-4" key={e.step}>
          <div className="sectionTitle">
            <h2>
              Step {e.step} · {e.proposed_tool}
            </h2>
            <Badge value={e.decision} />
          </div>
          <dl className="filters">
            {Object.entries({
              "Sanitized arguments":
                Object.keys(e.arguments)
                  .map((k) => k + " [redacted]")
                  .join(", ") || "None",
              Reason: e.reason,
              "Matched rules": e.matched_rules.join(", ") || "None",
              Risk: e.risk.score + " · " + e.risk.factor,
              Execution: e.execution,
              Usage:
                e.tokens +
                (e.tokens === 1 ? " token · " : " tokens · ") +
                fmt(e.elapsed_ms, "ms"),
            }).map(([label, value]) => (
              <div key={label}>
                <dt>{label}</dt>
                <dd>{value}</dd>
              </div>
            ))}
          </dl>
        </article>
      ))}
    </>
  );
}
