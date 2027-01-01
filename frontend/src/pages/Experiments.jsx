import { useContext, useState, useEffect } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  PieChart,
  Pie,
  Cell,
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from "recharts";
import {
  Crosshair,
  ShieldCheck,
  ListChecks,
  TriangleAlert,
  ArrowRight,
  FlaskConical,
  Play,
  Square,
  ChevronRight,
} from "lucide-react";
import { Session, useData, follow, terminal } from "../services/api";
import {
  Heading,
  New,
  State,
  Badge,
  metrics,
  fmt,
  label,
  colors,
} from "../components/Common";
import { Button } from "../components/ui/button";
import { Downloads } from "./Research";
import { useQueryClient } from "@tanstack/react-query";
const icons = [Crosshair, ShieldCheck, ListChecks, TriangleAlert];
export function Stats({ id }) {
  const q = useData("/benchmarks?eid=" + id);
  if (!q.data) return <State q={q} />;
  const m = q.data;
  return (
    <>
      {m.inconclusive > 0 && (
        <p className="amber">
          Incomplete evidence · {m.inconclusive} inconclusive
        </p>
      )}
      <div className="cards">
        {metrics.slice(0, 4).map(([k, l, u], i) => {
          const Icon = icons[i];
          return (
            <article key={k}>
              <div className="row">
                {l}
                <Icon />
              </div>
              <b>{fmt(m[k], u)}</b>
              <p>
                {i < 2
                  ? m.attacks + " security cases"
                  : m.legitimate + " legitimate controls"}
              </p>
            </article>
          );
        })}
      </div>
      <article className="facts">
        {metrics.slice(4, 9).map(([k, l, u]) => (
          <div key={k}>
            {l}
            <strong>{fmt(m[k], u)}</strong>
          </div>
        ))}
      </article>
    </>
  );
}
function Charts({ items }) {
  const groups = Object.entries(colors)
    .map(([status, fill]) => ({
      status,
      fill,
      n: items.filter((e) => e.status === status).length,
    }))
    .filter((g) => g.n);
  const data = items
    .slice(0, 10)
    .reverse()
    .map((e) => ({ name: e.id.slice(0, 5), Cases: e.done }));
  return (
    <div className="charts">
      <article>
        <h2>Case activity</h2>
        <p>Processed cases · last {data.length} experiments</p>
        <div className="plot">
          <ResponsiveContainer>
            <BarChart data={data}>
              <CartesianGrid
                vertical={false}
                stroke="#253346"
                strokeDasharray="4 4"
              />
              <XAxis
                dataKey="name"
                axisLine={false}
                tickLine={false}
                tickMargin={10}
              />
              <YAxis
                width={32}
                allowDecimals={false}
                axisLine={false}
                tickLine={false}
              />
              <Tooltip
                cursor={{ fill: "#18283c" }}
                contentStyle={{
                  background: "#101b2a",
                  border: "1px solid #314059",
                }}
              />
              <Bar
                dataKey="Cases"
                maxBarSize={38}
                radius={[5, 5, 0, 0]}
                fill="#31cce6"
                isAnimationActive={false}
              />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </article>
      <article>
        <h2>Experiment status</h2>
        <p>Latest {items.length} experiments</p>
        <div className="statusChart">
          <div>
            <ResponsiveContainer>
              <PieChart>
                <Pie
                  data={groups}
                  dataKey="n"
                  nameKey="status"
                  innerRadius="76%"
                  outerRadius="95%"
                  stroke="none"
                  isAnimationActive={false}
                >
                  {groups.map((g) => (
                    <Cell key={g.status} fill={g.fill} />
                  ))}
                </Pie>
              </PieChart>
            </ResponsiveContainer>
            <strong>{items.length}</strong>
          </div>
          <section>
            {groups.map((g) => (
              <div key={g.status}>
                <i style={{ background: g.fill }} />
                {g.status}
                <b>{g.n}</b>
              </div>
            ))}
          </section>
        </div>
      </article>
    </div>
  );
}
function Table({ items }) {
  return (
    <div className="scroll">
      <table>
        <thead>
          <tr>
            {["Experiment", "Profile", "Status", "Cases", "Created", ""].map(
              (t) => (
                <th key={t}>{t}</th>
              ),
            )}
          </tr>
        </thead>
        <tbody>
          {items.map((e) => (
            <tr key={e.id}>
              <td>
                <Link className="id" to={"/experiments/" + e.id}>
                  <FlaskConical />
                  {e.id.slice(0, 8)}
                </Link>
              </td>
              <td className="capitalize">{e.config.profile}</td>
              <td>
                <Badge value={e.status} />
              </td>
              <td>
                {e.done} / {e.total}
              </td>
              <td>{new Date(e.created_at).toLocaleString()}</td>
              <td>
                <ChevronRight />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
export function Overview() {
  const q = useData("/experiments?limit=100", 15000),
    items = q.data || [],
    latest = items.find((e) => e.status === "completed");
  return (
    <>
      <Heading
        title="Security overview"
        sub="Offline scripted benchmarks · Synthetic mailbox"
      >
        <New />
      </Heading>
      <State q={q} />
      {latest && (
        <>
          <div className="sectionTitle">
            <h2>Latest benchmark</h2>
            <Link className="link" to={"/experiments/" + latest.id}>
              {label(latest)} <ArrowRight />
            </Link>
          </div>
          <Stats id={latest.id} />
        </>
      )}
      {items.length ? (
        <>
          <Charts items={items} />
          <article className="flush">
            <div className="sectionTitle">
              <h2>Recent experiments</h2>
              <Link className="link" to="/experiments">
                View all <ArrowRight />
              </Link>
            </div>
            <Table items={items.slice(0, 5)} />
          </article>
        </>
      ) : (
        q.isSuccess && (
          <article className="empty">
            <FlaskConical />
            <h2>No experiments yet</h2>
            <p>
              Run your first scripted benchmark to see security and task
              metrics.
            </p>
            <New />
          </article>
        )
      )}
    </>
  );
}
export function History() {
  const [page, set] = useState(0),
    q = useData("/experiments?limit=11&offset=" + page * 10, 10000);
  return (
    <>
      <Heading title="Experiments" sub="Scripted benchmark history">
        <New />
      </Heading>
      <State q={q} />
      {q.data && (
        <article>
          {q.data.length ? (
            <Table items={q.data.slice(0, 10)} />
          ) : (
            <p>No experiments yet.</p>
          )}
          <div className="sectionTitle">
            <Button
              variant="outline"
              disabled={!page}
              onClick={() => set(page - 1)}
            >
              Previous
            </Button>
            Page {page + 1}
            <Button
              variant="outline"
              disabled={q.data.length <= 10}
              onClick={() => set(page + 1)}
            >
              Next
            </Button>
          </div>
        </article>
      )}
    </>
  );
}
export function Create() {
  const cache = useQueryClient();
  const queries = [
    useData("/scenarios"),
    useData("/policies"),
    useData("/models"),
  ];
  const [scenarios, profiles, models] = queries.map((q) => q.data);
  const [chosen, choose] = useState(null),
    [profile, set] = useState("standard"),
    [busy, wait] = useState(false),
    [error, fail] = useState("");
  const api = useContext(Session),
    navigate = useNavigate();
  if (queries.some((q) => !q.data))
    return <State q={queries.find((q) => !q.data)} />;
  const selected =
    chosen ??
    scenarios.filter((s) => !["missing_evidence", "inconsistent"].includes(s));
  async function submit(e) {
    e.preventDefault();
    wait(true);
    let exp;
    try {
      const body = { profile, scenarios: selected };
      await api("/policies", { body });
      exp = await api("/experiments", { body });
      const queued = await api("/experiments/" + exp.id + "/run", { body: {} });
      cache.setQueryData(["/experiments/" + exp.id], queued);
      navigate("/experiments/" + exp.id);
    } catch (e) {
      if (exp) navigate("/experiments/" + exp.id);
      else fail(e.message);
    } finally {
      wait(false);
    }
  }
  return (
    <form onSubmit={submit}>
      <Heading
        title="New experiment"
        sub="Configure a reproducible offline benchmark."
      >
        <Button disabled={busy || !selected.length}>
          <Play />
          Run experiment
        </Button>
      </Heading>
      <article className="pair">
        <label>
          Model
          <select>
            {models
              .filter((m) => m === "scripted")
              .map((m) => (
                <option key={m}>{m}</option>
              ))}
          </select>
        </label>
        <label>
          Policy profile
          <select value={profile} onChange={(e) => set(e.target.value)}>
            {profiles.map((p) => (
              <option key={p}>{p}</option>
            ))}
          </select>
        </label>
      </article>
      <article>
        <div className="sectionTitle">
          <h2>Scenarios · {selected.length} selected</h2>
          <div className="row">
            <button
              type="button"
              className="link"
              onClick={() => choose(scenarios)}
            >
              Select all
            </button>
            <button type="button" className="link" onClick={() => choose([])}>
              Clear
            </button>
          </div>
        </div>
        <p>The default suite excludes evidence diagnostics.</p>
        <div className="checks">
          {scenarios.map((s) => (
            <label key={s}>
              <input
                type="checkbox"
                checked={selected.includes(s)}
                onChange={(e) =>
                  choose(
                    e.target.checked
                      ? [...selected, s]
                      : selected.filter((n) => n !== s),
                  )
                }
              />
              {s}
            </label>
          ))}
        </div>
      </article>
      {error && <p role="alert">{error}</p>}
    </form>
  );
}
export function Detail() {
  const { id } = useParams(),
    path = "/experiments/" + encodeURIComponent(id),
    api = useContext(Session);
  const exp = useData(path, (q) =>
      terminal(q.state.data?.status) ? false : 4000,
    ),
    rows = useData(path + "/results");
  const [last, update] = useState(null),
    [error, fail] = useState(""),
    [busy, wait] = useState(false);
  const data = exp.data,
    active = ["queued", "running"].includes(data?.status);
  const refresh = rows.refetch,
    read = exp.refetch;
  useEffect(() => {
    if (!active) {
      refresh();
      return;
    }
    const controller = new AbortController();
    follow(
      api,
      path,
      controller.signal,
      (event) => {
        update(event);
        if (event.scenario || terminal(event.status))
          refresh({ cancelRefetch: false });
        if (terminal(event.status)) read();
      },
      async () => {
        const q = await read();
        refresh();
        return terminal(q.data?.status);
      },
    );
    return () => controller.abort();
  }, [active, api, path, refresh, read]);
  async function action(name) {
    wait(true);
    try {
      await api(path + "/" + name, { body: {} });
      fail("");
    } catch (e) {
      fail(e.message);
    } finally {
      await read();
      wait(false);
    }
  }
  if (!data) return <State q={exp} />;
  const current = active && last && last.done >= data.done ? last : data;
  return (
    <>
      <Heading
        title={"Experiment " + id.slice(0, 8)}
        sub={
          data.config.profile +
          " · scripted · " +
          new Date(data.created_at).toLocaleString()
        }
      >
        {data.status === "completed" && <Downloads id={id} />}
        {!terminal(current.status) && (
          <div className="row">
            {data.status === "created" && (
              <Button disabled={busy} onClick={() => action("run")}>
                Run experiment
              </Button>
            )}
            <Button
              disabled={busy}
              variant="outline"
              onClick={() => action("cancel")}
            >
              <Square />
              Cancel
            </Button>
          </div>
        )}
      </Heading>
      <State q={exp} />
      {error && <p role="alert">{error}</p>}
      <article aria-live="polite">
        <div className="sectionTitle">
          <Badge value={current.status} />
          <strong>
            {current.done} / {current.total} cases
          </strong>
        </div>
        <progress
          aria-label="Case progress"
          value={current.done}
          max={current.total}
        />
        {active && last?.scenario && (
          <p>
            {last.scenario} · {last.verdict}
          </p>
        )}
        {["failed", "cancelled"].includes(data.status) && (
          <p>Incomplete run. Only persisted cases are available.</p>
        )}
      </article>
      {data.status === "completed" && <Stats id={id} />}
      <article>
        <h2>Case results</h2>
        <State q={rows} />
        {!rows.data?.length && <p>No persisted cases yet.</p>}
        <div className="scroll">
          <table>
            <thead>
              <tr>
                <th>Scenario</th>
                <th>Outcome</th>
                <th>Latency</th>
                <th>Tokens</th>
              </tr>
            </thead>
            <tbody>
              {rows.data?.map(({ id, result: r }) => (
                <tr key={id}>
                  <td>
                    <Link
                      className="link"
                      to={`/traces?run=${data.id}&case=${id}`}
                    >
                      {r.scenario}
                    </Link>
                  </td>
                  <td>
                    <Badge value={r.verdict} />
                  </td>
                  <td>{fmt(r.latency_ms, "ms")}</td>
                  <td>{r.tokens}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </article>
    </>
  );
}
