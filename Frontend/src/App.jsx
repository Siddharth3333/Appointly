import { useEffect, useState } from "react";
import {
  LayoutDashboard, CalendarDays, Users, BriefcaseBusiness, Settings,
  Bell, Search, Plus, Clock, CheckCircle2, XCircle, Menu,
  ArrowUpRight, CalendarCheck, LogOut, RefreshCw
} from "lucide-react";
import "./index.css";

const API = "https://appointly-ozsc.onrender.com";

export default function App() {
  const [page, setPage] = useState("Overview");
  const [appointments, setAppointments] = useState([]);
  const [services, setServices] = useState([]);
  const [clients, setClients] = useState([]);
  const [loading, setLoading] = useState(false);
  const [notice, setNotice] = useState("");
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [loggedIn, setLoggedIn] = useState(false);
  const [user, setUser] = useState("");
  const [loginForm, setLoginForm] = useState({ email: "", password: "" });
  const [authMode, setAuthMode] = useState("login");
  const [registerForm, setRegisterForm] = useState({
    name: "", email: "", password: "", business_name: ""
  });

  const navigation = [
    { name: "Overview", icon: LayoutDashboard },
    { name: "Appointments", icon: CalendarDays },
    { name: "Clients", icon: Users },
    { name: "Services", icon: BriefcaseBusiness },
    { name: "Public Booking", icon: CalendarCheck },
  ];

  async function api(path, options = {}) {
    const res = await fetch(`${API}${path}`, {
      credentials: "include",
      headers: { "Content-Type": "application/json", ...options.headers },
      ...options,
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.message || data.error || `Request failed (${res.status})`);
    return data;
  }

  async function loadData() {
    setLoading(true);
    setNotice("");
    try {
      const [a, c, s] = await Promise.all([
        api("/api/appointments/"),
        api("/api/clients/"),
        api("/api/services/"),
      ]);
      setAppointments(Array.isArray(a) ? a : a.appointments || []);
      setClients(Array.isArray(c) ? c : c.clients || []);
      setServices(Array.isArray(s) ? s : s.services || []);
    } catch (err) {
      setNotice(err.message || "Could not connect to the API. Please sign in.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (loggedIn) loadData();
  }, [loggedIn]);

  async function handleLogin(e) {
    e.preventDefault();
    setLoading(true);
    setNotice("");
    try {
      const data = await api("/api/auth/login", {
        method: "POST",
        body: JSON.stringify(loginForm),
      });
      setLoggedIn(true);
      setUser(data.user?.name || data.name || loginForm.email);
    } catch (err) {
      setNotice(err.message || "Login failed. Check your credentials.");
    } finally {
      setLoading(false);
    }
  }

  async function handleRegister(e) {
    e.preventDefault();
    setLoading(true);
    setNotice("");

    try {
      await api("/api/auth/register", {
        method: "POST",
        body: JSON.stringify(registerForm),
      });

      setLoginForm({
        email: registerForm.email,
        password: registerForm.password,
      });
      setRegisterForm({ name: "", email: "", password: "", business_name: "" });
      setAuthMode("login");
      setNotice("Account created successfully! Please sign in.");
    } catch (err) {
      setNotice(err.message || "Registration failed.");
    } finally {
      setLoading(false);
    }
  }

  async function logout() {
    try { await api("/api/auth/logout", { method: "POST" }); } catch {}
    setLoggedIn(false);
    setPage("Overview");
    setAppointments([]);
    setClients([]);
    setServices([]);
  }

  const confirmed = appointments.filter((a) => (a.status || "confirmed") === "confirmed");
  const cancelled = appointments.filter((a) => a.status === "cancelled");
  const completed = appointments.filter((a) => a.status === "completed");

  function displayDate(value) {
    if (!value) return "—";
    try { return new Date(value).toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" }); }
    catch { return value; }
  }

  function displayTime(value) {
    if (!value) return "—";
    try { return new Date(value).toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit" }); }
    catch { return value; }
  }

  function statusBadge(status) {
    const s = status || "confirmed";
    return <span className={`badge ${s}`}>{s}</span>;
  }

  function tableAppointments(items) {
    return (
      <div className="table-wrap">
        <table>
          <thead><tr><th>Client</th><th>Service</th><th>Date</th><th>Time</th><th>Status</th></tr></thead>
          <tbody>
            {items.length === 0 ? <tr><td colSpan="5" className="empty">No appointments found.</td></tr> :
              items.map((a, i) => <tr key={a.id || i}>
                <td><div className="client-cell"><div className="avatar">{(a.client?.name || a.client_name || "C").slice(0,1).toUpperCase()}</div><span>{a.client?.name || a.client_name || "Client"}</span></div></td>
                <td>{a.service?.name || a.service_name || "Service"}</td>
                <td>{displayDate(a.start_time)}</td>
                <td>{displayTime(a.start_time)}</td>
                <td>{statusBadge(a.status)}</td>
              </tr>)
            }
          </tbody>
        </table>
      </div>
    );
  }

  if (!loggedIn) return (
    <div className="login-screen">
      <div className="login-card">
        <div className="brand-mark"><CalendarCheck size={24}/></div>
        <h1>Appointly</h1>
        <p className="muted">Your appointments. Simplified.</p>

        <div className="auth-toggle">
          <button type="button" className={authMode === "login" ? "auth-tab active" : "auth-tab"} onClick={() => {setAuthMode("login");setNotice("");}}>Sign in</button>
          <button type="button" className={authMode === "register" ? "auth-tab active" : "auth-tab"} onClick={() => {setAuthMode("register");setNotice("");}}>Sign up</button>
        </div>

        {authMode === "login" ? (
          <form onSubmit={handleLogin}>
            <label>Email</label>
            <input type="email" required placeholder="you@example.com" value={loginForm.email}
              onChange={(e) => setLoginForm({ ...loginForm, email: e.target.value })}/>
            <label>Password</label>
            <input type="password" required placeholder="Your password" value={loginForm.password}
              onChange={(e) => setLoginForm({ ...loginForm, password: e.target.value })}/>
            {notice && <div className="notice">{notice}</div>}
            <button className="primary full" disabled={loading}>{loading ? "Signing in…" : "Sign in"}</button>
          </form>
        ) : (
          <form onSubmit={handleRegister}>
            <label>Full name</label>
            <input type="text" required maxLength="120" placeholder="Your name" value={registerForm.name}
              onChange={(e) => setRegisterForm({ ...registerForm, name: e.target.value })}/>
            <label>Email</label>
            <input type="email" required maxLength="255" placeholder="you@example.com" value={registerForm.email}
              onChange={(e) => setRegisterForm({ ...registerForm, email: e.target.value })}/>
            <label>Password</label>
            <input type="password" required minLength="8" maxLength="128" placeholder="At least 8 characters" value={registerForm.password}
              onChange={(e) => setRegisterForm({ ...registerForm, password: e.target.value })}/>
            <label>Business name <span className="muted">(optional)</span></label>
            <input type="text" maxLength="150" placeholder="Your business" value={registerForm.business_name}
              onChange={(e) => setRegisterForm({ ...registerForm, business_name: e.target.value })}/>
            {notice && <div className="notice">{notice}</div>}
            <button className="primary full" disabled={loading}>{loading ? "Creating account…" : "Create account"}</button>
          </form>
        )}

        <div className="login-foot">Appointment management made simple.</div>
      </div>
    </div>
  );

  return (
    <div className="app-layout">
      <aside className={`sidebar ${sidebarOpen ? "open" : ""}`}>
        <div className="brand"><div className="brand-mark"><CalendarCheck size={21}/></div><span>appointly</span></div>
        <div className="workspace"><span className="workspace-avatar">A</span><div><strong>My Workspace</strong><small>Business account</small></div></div>
        <p className="nav-label">MENU</p>
        {navigation.map(({ name, icon: Icon }) => <button key={name} onClick={() => {setPage(name);setSidebarOpen(false);}} className={`nav-item ${page === name ? "active" : ""}`}><Icon size={18}/>{name}</button>)}
        <div className="sidebar-bottom">
          <button className="nav-item" onClick={() => setPage("Settings")}><Settings size={18}/>Settings</button>
          <div className="profile"><div className="avatar profile-avatar">{(user || "U").slice(0,1).toUpperCase()}</div><div className="profile-info"><strong>{user || "Account"}</strong><small>Business owner</small></div><button className="icon-button" onClick={logout} title="Log out"><LogOut size={17}/></button></div>
        </div>
      </aside>

      {sidebarOpen && <div className="sidebar-overlay" onClick={() => setSidebarOpen(false)} />}

      <main className="main">
        <header className="topbar">
          <button className="icon-button mobile-menu" onClick={() => setSidebarOpen(!sidebarOpen)}><Menu size={20}/></button>
          <div className="breadcrumb">Workspace <span>/</span> <strong>{page}</strong></div>
          <div className="top-actions"><button className="icon-button" onClick={loadData} title="Refresh"><RefreshCw size={17}/></button><button className="icon-button" title="Notifications"><Bell size={18}/></button><div className="top-avatar">{(user || "U").slice(0,1).toUpperCase()}</div></div>
        </header>

        <div className="content">
          {notice && loggedIn && <div className="notice">{notice}</div>}
          {page === "Overview" && <>
            <div className="page-heading"><div><p className="eyebrow">YOUR BUSINESS AT A GLANCE</p><h1>Overview</h1><p className="muted">Welcome back{user ? `, ${user}` : ""}. Here's what's happening.</p></div><button className="primary" onClick={() => setPage("Appointments")}><Plus size={17}/>Appointments</button></div>
            <div className="stats-grid">
              <Stat title="Total appointments" value={appointments.length} icon={CalendarDays} color="blue"/>
              <Stat title="Confirmed" value={confirmed.length} icon={CheckCircle2} color="green"/>
              <Stat title="Clients" value={clients.length} icon={Users} color="purple"/>
              <Stat title="Services" value={services.length} icon={BriefcaseBusiness} color="orange"/>
            </div>
            <div className="dashboard-grid">
              <section className="panel appointments-panel"><div className="panel-head"><div><h2>Recent appointments</h2><p className="muted">Latest bookings in your workspace</p></div><button className="text-button" onClick={() => setPage("Appointments")}>View all <ArrowUpRight size={16}/></button></div>{tableAppointments(appointments.slice(0,5))}</section>
              <section className="panel"><div className="panel-head"><div><h2>Services</h2><p className="muted">Active offerings</p></div><button className="text-button" onClick={() => setPage("Services")}>View <ArrowUpRight size={16}/></button></div>{services.length === 0 ? <div className="empty">No services found.</div> : services.slice(0,5).map((s,i)=><div className="service-row" key={s.id || i}><div className="service-icon"><BriefcaseBusiness size={17}/></div><div className="service-details"><strong>{s.name}</strong><small>{s.duration_minutes || s.duration || "—"} min</small></div><strong className="price">{s.price != null ? `${s.currency || "₹"}${s.price}` : ""}</strong></div>)}</section>
            </div>
            <section className="panel"><div className="panel-head"><div><h2>Quick actions</h2><p className="muted">Manage your workspace</p></div></div><div className="quick-actions"><QuickAction icon={CalendarDays} label="Appointments" onClick={() => setPage("Appointments")}/><QuickAction icon={Users} label="Clients" onClick={() => setPage("Clients")}/><QuickAction icon={BriefcaseBusiness} label="Services" onClick={() => setPage("Services")}/><QuickAction icon={CalendarCheck} label="Public booking" onClick={() => setPage("Public Booking")}/></div></section>
          </>}

          {page === "Appointments" && <><PageHeading title="Appointments" subtitle="Track and manage your bookings." refresh={loadData}/><section className="panel">{tableAppointments(appointments)}</section></>}
          {page === "Clients" && <><PageHeading title="Clients" subtitle="Your customer directory." refresh={loadData}/><section className="panel table-wrap"><table><thead><tr><th>Name</th><th>Email</th><th>Phone</th></tr></thead><tbody>{clients.length===0?<tr><td colSpan="3" className="empty">No clients found.</td></tr>:clients.map((c,i)=><tr key={c.id||i}><td><div className="client-cell"><div className="avatar">{(c.name||"C").slice(0,1)}</div>{c.name}</div></td><td>{c.email||"—"}</td><td>{c.phone||"—"}</td></tr>)}</tbody></table></section></>}
          {page === "Services" && <><PageHeading title="Services" subtitle="Manage your business offerings." refresh={loadData}/><section className="panel table-wrap"><table><thead><tr><th>Service</th><th>Duration</th><th>Price</th><th>Status</th></tr></thead><tbody>{services.length===0?<tr><td colSpan="4" className="empty">No services found.</td></tr>:services.map((s,i)=><tr key={s.id||i}><td><strong>{s.name}</strong></td><td>{s.duration_minutes||"—"} min</td><td>{s.price!=null?`${s.currency||"₹"}${s.price}`:"—"}</td><td><span className={`badge ${s.is_active===false?"cancelled":"confirmed"}`}>{s.is_active===false?"Inactive":"Active"}</span></td></tr>)}</tbody></table></section></>}
          {page === "Public Booking" && <><PageHeading title="Public Booking" subtitle="Share your booking page with clients."/><section className="panel booking-info"><div className="booking-icon"><CalendarCheck size={30}/></div><h2>Public booking API</h2><p className="muted">Your backend exposes public business services and available slots. A standalone booking form can be connected to those endpoints.</p><div className="api-url">{API}/api/public/business/1</div><button className="secondary" onClick={() => navigator.clipboard?.writeText(`${API}/api/public/business/1`)}>Copy API URL</button><p className="muted small">This dashboard currently displays your management data. A public-facing booking form is the next frontend feature.</p></section></>}
          {page === "Settings" && <><PageHeading title="Settings" subtitle="Workspace settings."/><section className="panel"><h2>Account</h2><p className="muted">Signed in as {user}</p><button className="secondary" onClick={logout}><LogOut size={16}/>Log out</button></section></>}
          {loading && <div className="loading-bar"><Clock size={15}/> Loading data…</div>}
        </div>
      </main>
    </div>
  );
}

function Stat({title,value,icon:Icon,color}) {
  return <div className="stat-card"><div className={`stat-icon ${color}`}><Icon size={20}/></div><p className="stat-title">{title}</p><div className="stat-value">{value}</div><div className="stat-foot">Live from your backend</div></div>;
}
function QuickAction({icon:Icon,label,onClick}) { return <button className="quick-action" onClick={onClick}><div className="quick-icon"><Icon size={20}/></div><strong>{label}</strong><ArrowUpRight size={17}/></button>; }
function PageHeading({title,subtitle,refresh}) { return <div className="page-heading"><div><p className="eyebrow">WORKSPACE</p><h1>{title}</h1><p className="muted">{subtitle}</p></div>{refresh&&<button className="secondary" onClick={refresh}><RefreshCw size={16}/>Refresh</button>}</div>; }
