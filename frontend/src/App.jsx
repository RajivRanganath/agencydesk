import React, { useContext, useState, useEffect } from 'react';
import { BrowserRouter, Routes, Route, Navigate, useNavigate, useLocation, Link } from 'react-router-dom';
import { AuthProvider, AuthContext } from './contexts/AuthContext';
import { LogOut, LayoutDashboard, CheckSquare, Folder, Users, Clock, FileText, Upload, MessageSquare, Bell } from 'lucide-react';
import api from './services/api';

/* ─────────────── LOGIN ─────────────── */
const Login = () => {
  const { login } = useContext(AuthContext);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [demoAccounts, setDemoAccounts] = useState([]);
  const [signingIn, setSigningIn] = useState(false);

  useEffect(() => {
    // Empty unless the server runs in demo mode
    api.get('/demo').then((res) => setDemoAccounts(res.data.accounts)).catch(() => {});
  }, []);

  const signIn = async (accountEmail, accountPassword) => {
    setError('');
    setSigningIn(true);
    try {
      await login(accountEmail, accountPassword);
    } catch (err) {
      setError(err.response?.status === 401
        ? 'Invalid credentials. Please try again.'
        : 'Could not reach the server. Please try again in a moment.');
      setSigningIn(false);
    }
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    signIn(email, password);
  };

  return (
    <div className="login-container">
      <div className="card login-box animate-in">
        <h1>Welcome back</h1>
        <p>Log in to AgencyDesk to manage your projects.</p>
        {error && <div className="badge badge-internal" style={{ marginBottom: '1rem', display: 'block', padding: '0.5rem' }}>{error}</div>}
        {demoAccounts.length > 0 && (
          <div className="demo-box">
            <h2>Try the demo</h2>
            {demoAccounts.map((a) => (
              <button key={a.email} type="button" className="btn btn-secondary demo-account" disabled={signingIn} onClick={() => signIn(a.email, a.password)}>
                {a.label}
                <span>{a.description}</span>
              </button>
            ))}
            <p>Sample data only. Changes are shared with other visitors and reset regularly.</p>
          </div>
        )}
        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label className="form-label">Email Address</label>
            <input type="email" className="form-input" value={email} onChange={(e) => setEmail(e.target.value)} required placeholder="name@example.com" />
          </div>
          <div className="form-group">
            <label className="form-label">Password</label>
            <input type="password" className="form-input" value={password} onChange={(e) => setPassword(e.target.value)} required placeholder="••••••••" />
          </div>
          <button type="submit" className="btn btn-primary" style={{ width: '100%' }} disabled={signingIn}>Sign In</button>
        </form>
      </div>
    </div>
  );
};

/* ─────────────── SIDEBAR LAYOUT ─────────────── */
const AppLayout = ({ children }) => {
  const { user, currentAgency, logout, switchAgency, memberships } = useContext(AuthContext);
  const navigate = useNavigate();
  const location = useLocation();

  if (!user || !currentAgency) return <Navigate to="/login" />;
  const isClient = currentAgency.role === 'client_user';
  const active = (path) => location.pathname === path ? 'var(--surface-hover)' : 'transparent';

  return (
    <div className="app-container">
      <div className="sidebar">
        <div>
          <h2 style={{ color: 'var(--accent-color)', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <LayoutDashboard size={24} /> AgencyDesk
          </h2>
          <p style={{ fontSize: '0.875rem' }}>{user.full_name}</p>
        </div>
        <div style={{ flex: 1 }}>
          <div className="form-group">
            <label className="form-label">Current Context</label>
            <select className="form-input" value={currentAgency.agency_id} onChange={(e) => switchAgency(e.target.value)}>
              {memberships.map(m => (
                <option key={m.agency_id} value={m.agency_id}>
                  {m.agency_name} ({m.role.replace(/_/g, ' ')})
                </option>
              ))}
            </select>
          </div>
          <nav style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem', marginTop: '2rem' }}>
            <Link to="/" style={{ padding: '0.5rem', borderRadius: '8px', background: active('/'), display: 'flex', alignItems: 'center', gap: '0.5rem', cursor: 'pointer', textDecoration: 'none', color: 'inherit' }}>
              <LayoutDashboard size={18} /> Overview
            </Link>
            <Link to="/projects" style={{ padding: '0.5rem', borderRadius: '8px', background: active('/projects'), display: 'flex', alignItems: 'center', gap: '0.5rem', cursor: 'pointer', textDecoration: 'none', color: 'var(--text-secondary)' }}>
              <Folder size={18} /> Projects
            </Link>
            <Link to="/tasks" style={{ padding: '0.5rem', borderRadius: '8px', background: active('/tasks'), display: 'flex', alignItems: 'center', gap: '0.5rem', cursor: 'pointer', textDecoration: 'none', color: 'var(--text-secondary)' }}>
              <CheckSquare size={18} /> Tasks
            </Link>
            {!isClient && (
              <Link to="/team" style={{ padding: '0.5rem', borderRadius: '8px', background: active('/team'), display: 'flex', alignItems: 'center', gap: '0.5rem', cursor: 'pointer', textDecoration: 'none', color: 'var(--text-secondary)' }}>
                <Users size={18} /> Team
              </Link>
            )}
          </nav>
        </div>
        <button className="btn btn-secondary" onClick={() => { logout(); window.location.href = '/login'; }} style={{ width: '100%', justifyContent: 'flex-start' }}>
          <LogOut size={18} /> Logout
        </button>
      </div>
      <div className="main-content">
        {children}
      </div>
    </div>
  );
};

/* ─────────────── OVERVIEW / DASHBOARD PAGE ─────────────── */
const OverviewPage = () => {
  const { user, currentAgency } = useContext(AuthContext);
  const [projects, setProjects] = useState([]);
  const [tasks, setTasks] = useState([]);
  const [dashboards, setDashboards] = useState({});
  const [loading, setLoading] = useState(true);
  const isClient = currentAgency?.role === 'client_user';

  useEffect(() => {
    const fetchData = async () => {
      try {
        const projRes = await api.get('/projects/');
        setProjects(projRes.data);

        const taskRes = await api.get('/tasks/');
        setTasks(taskRes.data);

        // Fetch dashboard for each project
        const dashData = {};
        for (const p of projRes.data) {
          try {
            const d = await api.get(`/dashboard/${p.id}`);
            dashData[p.id] = d.data;
          } catch (e) { /* ignore */ }
        }
        setDashboards(dashData);
      } catch (e) { console.error(e); }
      setLoading(false);
    };
    fetchData();
  }, [currentAgency]);

  if (loading) return <p>Loading data...</p>;

  const totalTasks = Object.values(dashboards).reduce((s, d) => s + d.total_tasks, 0);
  const todoTasks = Object.values(dashboards).reduce((s, d) => s + d.todo_tasks, 0);
  const inProgressTasks = Object.values(dashboards).reduce((s, d) => s + d.in_progress_tasks, 0);
  const doneTasks = Object.values(dashboards).reduce((s, d) => s + d.done_tasks, 0);
  const totalHours = Object.values(dashboards).reduce((s, d) => s + d.total_hours_logged, 0);

  return (
    <>
      <header style={{ marginBottom: '2rem' }}>
        <h1>Welcome, {user.full_name.split(' ')[0]}</h1>
        <p>Here is your overview for {isClient ? 'your projects' : 'agency projects'}.</p>
      </header>

      <div className="stats-grid animate-in">
        <div className="card stat-card">
          <div className="stat-value">{projects.length}</div>
          <div style={{ color: 'var(--text-secondary)' }}>Active Projects</div>
        </div>
        <div className="card stat-card">
          <div className="stat-value">{todoTasks + inProgressTasks}</div>
          <div style={{ color: 'var(--text-secondary)' }}>Pending Tasks</div>
        </div>
        <div className="card stat-card">
          <div className="stat-value">{doneTasks}</div>
          <div style={{ color: 'var(--text-secondary)' }}>Completed Tasks</div>
        </div>
        {!isClient && (
          <div className="card stat-card">
            <div className="stat-value">{totalHours.toFixed(1)}</div>
            <div style={{ color: 'var(--text-secondary)' }}>Hours Logged</div>
          </div>
        )}
      </div>

      <section className="animate-in" style={{ animationDelay: '0.1s', marginTop: '2rem' }}>
        <h2 style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}><CheckSquare size={20} /> Tasks ({tasks.length})</h2>
        <div className="task-list">
          {tasks.length === 0 && <p style={{ color: 'var(--text-secondary)', padding: '1rem' }}>No tasks found.</p>}
          {tasks.map(t => (
            <div className="task-item" key={t.id} style={t.is_internal ? { borderLeftColor: 'var(--error-color)' } : {}}>
              <div>
                <h3 style={{ marginBottom: '0.25rem' }}>{t.title}</h3>
                <p style={{ margin: 0, fontSize: '0.875rem', color: 'var(--text-secondary)' }}>
                  Priority: {t.priority} {t.due_date ? `• Due: ${t.due_date}` : ''}
                </p>
              </div>
              <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center' }}>
                {t.is_internal && <span className="badge badge-internal">Internal</span>}
                <span className={`badge badge-${t.status}`}>{t.status.replace('_', ' ')}</span>
              </div>
            </div>
          ))}
        </div>
      </section>
    </>
  );
};

/* ─────────────── PROJECTS PAGE ─────────────── */
const ProjectsPage = () => {
  const { currentAgency } = useContext(AuthContext);
  const [projects, setProjects] = useState([]);
  const [dashboards, setDashboards] = useState({});
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const res = await api.get('/projects/');
        setProjects(res.data);
        const dashData = {};
        for (const p of res.data) {
          try {
            const d = await api.get(`/dashboard/${p.id}`);
            dashData[p.id] = d.data;
          } catch (e) { /* ignore */ }
        }
        setDashboards(dashData);
      } catch (e) { console.error(e); }
      setLoading(false);
    };
    fetchData();
  }, [currentAgency]);

  if (loading) return <p>Loading projects...</p>;
  const isClient = currentAgency?.role === 'client_user';

  return (
    <>
      <header style={{ marginBottom: '2rem' }}>
        <h1 style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}><Folder size={28} /> Projects</h1>
      </header>
      {projects.length === 0 && <p style={{ color: 'var(--text-secondary)' }}>No projects found for this agency context.</p>}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(min(340px, 100%), 1fr))', gap: '1.5rem' }}>
        {projects.map(p => {
          const d = dashboards[p.id];
          return (
            <div className="card animate-in" key={p.id} style={{ padding: '1.5rem' }}>
              <h3 style={{ marginBottom: '0.5rem' }}>{p.name}</h3>
              <p style={{ fontSize: '0.875rem', color: 'var(--text-secondary)', marginBottom: '1rem' }}>Client: {p.client_name}</p>
              {d && (
                <div style={{ display: 'grid', gridTemplateColumns: isClient ? '1fr 1fr 1fr' : '1fr 1fr 1fr 1fr', gap: '0.75rem' }}>
                  <div style={{ textAlign: 'center' }}>
                    <div style={{ fontSize: '1.25rem', fontWeight: 700 }}>{d.total_tasks}</div>
                    <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>Total</div>
                  </div>
                  <div style={{ textAlign: 'center' }}>
                    <div style={{ fontSize: '1.25rem', fontWeight: 700, color: 'var(--warning-color)' }}>{d.in_progress_tasks}</div>
                    <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>Active</div>
                  </div>
                  <div style={{ textAlign: 'center' }}>
                    <div style={{ fontSize: '1.25rem', fontWeight: 700, color: 'var(--success-color)' }}>{d.done_tasks}</div>
                    <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>Done</div>
                  </div>
                  {!isClient && (
                    <div style={{ textAlign: 'center' }}>
                      <div style={{ fontSize: '1.25rem', fontWeight: 700, color: 'var(--accent-color)' }}>{d.total_hours_logged.toFixed(1)}h</div>
                      <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>Hours</div>
                    </div>
                  )}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </>
  );
};

/* ─────────────── TASKS PAGE ─────────────── */
const TasksPage = () => {
  const { currentAgency } = useContext(AuthContext);
  const [tasks, setTasks] = useState([]);
  const [loading, setLoading] = useState(true);
  const isClient = currentAgency?.role === 'client_user';

  useEffect(() => {
    const fetchData = async () => {
      try {
        const res = await api.get('/tasks/');
        setTasks(res.data);
      } catch (e) { console.error(e); }
      setLoading(false);
    };
    fetchData();
  }, [currentAgency]);

  if (loading) return <p>Loading tasks...</p>;

  const grouped = {
    todo: tasks.filter(t => t.status === 'todo'),
    in_progress: tasks.filter(t => t.status === 'in_progress'),
    done: tasks.filter(t => t.status === 'done'),
  };

  const TaskCard = ({ task }) => (
    <div className="card" style={{ padding: '1rem', marginBottom: '0.75rem' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
        <h4 style={{ margin: 0, fontSize: '0.95rem' }}>{task.title}</h4>
        {task.is_internal && <span className="badge badge-internal" style={{ fontSize: '0.7rem' }}>Internal</span>}
      </div>
      <div style={{ display: 'flex', gap: '0.5rem', marginTop: '0.5rem', flexWrap: 'wrap' }}>
        <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>Priority: {task.priority}</span>
        {task.due_date && <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>• Due: {task.due_date}</span>}
      </div>
    </div>
  );

  return (
    <>
      <header style={{ marginBottom: '2rem' }}>
        <h1 style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}><CheckSquare size={28} /> Task Board</h1>
        <p style={{ color: 'var(--text-secondary)' }}>
          {isClient ? 'Showing only client-visible tasks' : `Showing all tasks (${tasks.filter(t => t.is_internal).length} internal)`}
        </p>
      </header>
      <div className="task-board">
        {Object.entries(grouped).map(([status, items]) => (
          <div key={status}>
            <h3 style={{ textTransform: 'capitalize', display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '1rem' }}>
              <span className={`badge badge-${status}`}>{status.replace('_', ' ')}</span>
              <span style={{ color: 'var(--text-secondary)', fontSize: '0.875rem' }}>({items.length})</span>
            </h3>
            {items.map(t => <TaskCard key={t.id} task={t} />)}
            {items.length === 0 && <p style={{ color: 'var(--text-secondary)', fontSize: '0.875rem' }}>No tasks</p>}
          </div>
        ))}
      </div>
    </>
  );
};

/* ─────────────── TEAM PAGE (Agency only) ─────────────── */
const TeamPage = () => {
  return (
    <>
      <header style={{ marginBottom: '2rem' }}>
        <h1 style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}><Users size={28} /> Team</h1>
        <p style={{ color: 'var(--text-secondary)' }}>Team management is available via the API. Use POST /api/invitations to invite members.</p>
      </header>
      <div className="card" style={{ padding: '1.5rem' }}>
        <p>Team member management is handled through the backend API endpoints:</p>
        <ul style={{ color: 'var(--text-secondary)', lineHeight: 2 }}>
          <li><code>POST /api/invitations/</code> — Invite a new team member or client</li>
          <li><code>POST /api/invitations/:id/accept</code> — Accept an invitation</li>
          <li><code>DELETE /api/projects/:id/members/:userId</code> — Remove a member from a project</li>
        </ul>
      </div>
    </>
  );
};

/* ─────────────── MAIN APP ─────────────── */
const AppContent = () => {
  const { user, loading } = useContext(AuthContext);

  if (loading) {
    return <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100vh', background: 'var(--bg-color)', color: 'var(--text-primary)' }}>Loading AgencyDesk...</div>;
  }

  return (
    <Routes>
      <Route path="/login" element={user ? <Navigate to="/" /> : <Login />} />
      <Route path="/" element={<AppLayout><OverviewPage /></AppLayout>} />
      <Route path="/projects" element={<AppLayout><ProjectsPage /></AppLayout>} />
      <Route path="/tasks" element={<AppLayout><TasksPage /></AppLayout>} />
      <Route path="/team" element={<AppLayout><TeamPage /></AppLayout>} />
      <Route path="*" element={<Navigate to="/" />} />
    </Routes>
  );
};

const App = () => {
  return (
    <AuthProvider>
      <BrowserRouter>
        <AppContent />
      </BrowserRouter>
    </AuthProvider>
  );
};

export default App;
