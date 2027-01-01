import { useState, useMemo, useEffect } from "react";
import {
  Routes,
  Route,
  Link,
  NavLink,
  useLocation,
  useNavigate,
  Navigate,
} from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import {
  ShieldCheck,
  LayoutDashboard,
  FlaskConical,
  Layers,
  Shield,
  GitCompareArrows,
  ScanLine,
  LogOut,
  Menu,
  Plus,
  ArrowRight,
  Radio,
  ChevronRight,
  Activity,
} from "lucide-react";
import { client, Session, useData } from "./services/api";
import { Button } from "./components/ui/button";
import { Overview, History, Create, Detail } from "./pages/Experiments";
import { Compare, Library, Policies, Traces } from "./pages/Research";
const links = [
  ["/", "Overview", LayoutDashboard],
  ["/experiments", "Experiments", FlaskConical],
  ["/scenarios", "Scenario library", Layers],
  ["/policies", "Policy profiles", Shield],
  ["/traces", "Trace explorer", ScanLine],
  ["/compare", "Compare", GitCompareArrows],
];
function Brand() {
  return (
    <div className="brand">
      <ShieldCheck />
      Agent<span>Sentinel</span>
    </div>
  );
}
function Auth({ login, expired }) {
  const [register, set] = useState(false),
    [error, fail] = useState(""),
    [busy, wait] = useState(false);
  async function submit(e) {
    e.preventDefault();
    const body = Object.fromEntries(new FormData(e.currentTarget));
    wait(true);
    fail("");
    try {
      const api = client();
      if (register) await api("/auth/register", { body });
      login({
        ...(await api("/auth/login", { body })),
        username: body.username,
      });
    } catch (e) {
      fail(e.message);
    } finally {
      wait(false);
    }
  }
  return (
    <main className="login">
      <section className="cover">
        <Brand />
        <div className="radar">
          <ShieldCheck />
        </div>
        <div>
          <small>SECURITY RESEARCH LAB</small>
          <h1>
            Agent security
            <br />
            testing workspace
          </h1>
          <p>Run isolated benchmarks and inspect policy decisions.</p>
        </div>
      </section>
      <form onSubmit={submit}>
        <div className="lg:hidden">
          <Brand />
        </div>
        <h1>{register ? "Create account" : "Sign in"}</h1>
        <p>
          {expired
            ? "Your session expired. Sign in again."
            : "Use synthetic lab credentials only."}
        </p>
        <label>
          Username
          <input
            name="username"
            pattern="[a-z][a-z0-9_]{2,39}"
            required
            autoComplete="username"
          />
        </label>
        {register && (
          <p>
            3–40 lowercase letters, digits or underscores. Start with a letter.
          </p>
        )}
        <label>
          Password
          <input
            name="password"
            type="password"
            minLength={12}
            maxLength={128}
            autoComplete={register ? "new-password" : "current-password"}
            required
          />
        </label>
        <p>12–128 characters</p>
        {error && <p role="alert">{error}</p>}
        <Button disabled={busy} className="w-full my-6">
          {register ? "Register" : "Sign in"} <ArrowRight />
        </Button>
        <button
          className="link"
          type="button"
          onClick={() => {
            set(!register);
            fail("");
          }}
        >
          {register ? "Back to sign in" : "Create account"}
        </button>
      </form>
    </main>
  );
}
function Shell({ name, logout }) {
  const [open, toggle] = useState(false),
    loc = useLocation(),
    ready = useData("/ready", 30000);
  useEffect(() => {
    toggle(false);
    window.scrollTo(0, 0);
  }, [loc.pathname]);
  const title =
    links.find(([url]) =>
      url === "/" ? loc.pathname === "/" : loc.pathname.startsWith(url),
    )?.[1] || "New experiment";
  return (
    <>
      <aside className={open ? "open" : ""}>
        <Brand />
        <nav>
          <small>WORKSPACE</small>
          {links.map(([url, text, Icon]) => (
            <NavLink
              end={url === "/"}
              key={url}
              to={url}
              onClick={() => toggle(false)}
            >
              <Icon />
              {text}
            </NavLink>
          ))}
        </nav>
        <footer>
          <div className="lab">
            <Radio /> Synthetic lab<p>Gateway enforced</p>
          </div>
          <div className="row">
            <b className="avatar">{name[0].toUpperCase()}</b>
            <strong className="truncate">{name}</strong>
            <button aria-label="Log out" onClick={logout}>
              <LogOut />
            </button>
          </div>
        </footer>
      </aside>
      {open && (
        <button
          className="scrim"
          aria-label="Close menu"
          onClick={() => toggle(false)}
        />
      )}
      <div className="workspace">
        <header>
          <button
            className="lg:hidden"
            aria-label="Menu"
            onClick={() => toggle(!open)}
          >
            <Menu />
          </button>
          <span className="hidden sm:inline">Workspace</span>
          <ChevronRight className="hidden sm:block" />
          {title}
          <div className={"signal " + (ready.isSuccess ? "green" : "amber")}>
            <i />
            {ready.isSuccess
              ? "API online"
              : ready.isPending
                ? "Checking"
                : "API offline"}
          </div>
        </header>
        <main>
          <Routes>
            <Route path="/scenarios" element={<Library />} />
            <Route path="/policies" element={<Policies />} />
            <Route path="/traces" element={<Traces />} />
            <Route path="/compare" element={<Compare />} />
            <Route path="/" element={<Overview />} />
            <Route path="/experiments" element={<History />} />
            <Route path="/new" element={<Create />} />
            <Route
              path="/experiments/:id"
              element={<Detail key={loc.pathname} />}
            />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </main>
      </div>
    </>
  );
}
export default function App() {
  const [session, set] = useState(null),
    [expired, mark] = useState(false),
    navigate = useNavigate();
  const cache = useMemo(
    () => new QueryClient({ defaultOptions: { queries: { retry: false } } }),
    [session],
  );
  function logout(expired = false) {
    if (!expired) api("/auth/logout", { body: {}, raw: true }).catch(() => {});
    cache.clear();
    set(null);
    mark(expired);
    navigate("/", { replace: true });
  }
  const api = useMemo(
    () => client(session?.access_token, () => logout(true)),
    [session],
  );
  useEffect(() => {
    if (session) {
      const t = setTimeout(
        () => logout(true),
        Date.parse(session.expires) - Date.now(),
      );
      return () => clearTimeout(t);
    }
  }, [session]);
  return session ? (
    <QueryClientProvider client={cache}>
      <Session.Provider value={api}>
        <Shell name={session.username} logout={() => logout()} />
      </Session.Provider>
    </QueryClientProvider>
  ) : (
    <Auth login={set} expired={expired} />
  );
}
