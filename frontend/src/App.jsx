import React, { useContext } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider, AuthContext } from './contexts/AuthContext';
import { LogOut, LayoutDashboard, CheckSquare, Folder, Users } from 'lucide-react';

const Login = () => {
  const { login } = useContext(AuthContext);
  const [email, setEmail] = React.useState('');
  const [password, setPassword] = React.useState('');
  const [error, setError] = React.useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      await login(email, password);
    } catch (err) {
      setError('Invalid credentials. Please try again.');
    }
  };

  return (
    <div className="login-container">
      <div className="card login-box animate-in">
        <h1>Welcome back</h1>
        <p>Log in to AgencyDesk to manage your projects.</p>
        
        {error && <div className="badge badge-internal" style={{ marginBottom: '1rem', display: 'block', padding: '0.5rem' }}>{error}</div>}
        
        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label className="form-label">Email Address</label>
            <input 
              type="email" 
              className="form-input" 
              value={email} 
              onChange={(e) => setEmail(e.target.value)} 
              required 
              placeholder="name@example.com"
            />
          </div>
          <div className="form-group">
            <label className="form-label">Password</label>
            <input 
              type="password" 
              className="form-input" 
              value={password} 
              onChange={(e) => setPassword(e.target.value)} 
              required 
              placeholder="••••••••"
            />
          </div>
          <button type="submit" className="btn btn-primary" style={{ width: '100%' }}>Sign In</button>
        </form>
      </div>
    </div>
  );
};

const Dashboard = () => {
  const { user, currentAgency, logout, switchAgency, memberships } = useContext(AuthContext);

  if (!user || !currentAgency) {
    return <Navigate to="/login" />;
  }

  const isClient = currentAgency.role === 'client_user';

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
            <select 
              className="form-input" 
              value={currentAgency.agency_id} 
              onChange={(e) => switchAgency(e.target.value)}
            >
              {memberships.map(m => (
                <option key={m.agency_id} value={m.agency_id}>
                  Agency {m.agency_id.substring(0, 4)} ({m.role.replace('_', ' ')})
                </option>
              ))}
            </select>
          </div>

          <nav style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem', marginTop: '2rem' }}>
            <div style={{ padding: '0.5rem', borderRadius: '8px', background: 'var(--surface-hover)', display: 'flex', alignItems: 'center', gap: '0.5rem', cursor: 'pointer' }}>
              <LayoutDashboard size={18} /> Overview
            </div>
            <div style={{ padding: '0.5rem', borderRadius: '8px', display: 'flex', alignItems: 'center', gap: '0.5rem', cursor: 'pointer', color: 'var(--text-secondary)' }}>
              <Folder size={18} /> Projects
            </div>
            <div style={{ padding: '0.5rem', borderRadius: '8px', display: 'flex', alignItems: 'center', gap: '0.5rem', cursor: 'pointer', color: 'var(--text-secondary)' }}>
              <CheckSquare size={18} /> Tasks
            </div>
            {!isClient && (
              <div style={{ padding: '0.5rem', borderRadius: '8px', display: 'flex', alignItems: 'center', gap: '0.5rem', cursor: 'pointer', color: 'var(--text-secondary)' }}>
                <Users size={18} /> Team
              </div>
            )}
          </nav>
        </div>

        <button className="btn btn-secondary" onClick={logout} style={{ width: '100%', justifyContent: 'flex-start' }}>
          <LogOut size={18} /> Logout
        </button>
      </div>
      
      <div className="main-content">
        <header style={{ marginBottom: '2rem' }}>
          <h1>Welcome, {user.full_name.split(' ')[0]}</h1>
          <p>Here is your overview for {isClient ? 'your projects' : 'agency projects'}.</p>
        </header>

        <div className="stats-grid animate-in">
          <div className="card stat-card">
            <div className="stat-value">3</div>
            <div style={{ color: 'var(--text-secondary)' }}>Active Projects</div>
          </div>
          <div className="card stat-card">
            <div className="stat-value">12</div>
            <div style={{ color: 'var(--text-secondary)' }}>Pending Tasks</div>
          </div>
          {!isClient && (
            <div className="card stat-card">
              <div className="stat-value">42.5</div>
              <div style={{ color: 'var(--text-secondary)' }}>Hours Logged</div>
            </div>
          )}
        </div>

        <section className="animate-in" style={{ animationDelay: '0.1s' }}>
          <h2 style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}><CheckSquare size={20} /> Recent Tasks</h2>
          <div className="task-list">
            <div className="task-item">
              <div>
                <h3 style={{ marginBottom: '0.25rem' }}>Review final homepage design</h3>
                <p style={{ margin: 0, fontSize: '0.875rem' }}>Project: Website Redesign</p>
              </div>
              <div style={{ display: 'flex', gap: '1rem', alignItems: 'center' }}>
                <span className="badge badge-in_progress">In Progress</span>
              </div>
            </div>
            {!isClient && (
              <div className="task-item" style={{ borderLeftColor: 'var(--error-color)' }}>
                <div>
                  <h3 style={{ marginBottom: '0.25rem' }}>Internal sync meeting notes</h3>
                  <p style={{ margin: 0, fontSize: '0.875rem' }}>Project: Marketing Campaign</p>
                </div>
                <div style={{ display: 'flex', gap: '1rem', alignItems: 'center' }}>
                  <span className="badge badge-internal">Internal</span>
                  <span className="badge badge-todo">Todo</span>
                </div>
              </div>
            )}
            <div className="task-item">
              <div>
                <h3 style={{ marginBottom: '0.25rem' }}>Approve brand guidelines</h3>
                <p style={{ margin: 0, fontSize: '0.875rem' }}>Project: Website Redesign</p>
              </div>
              <div style={{ display: 'flex', gap: '1rem', alignItems: 'center' }}>
                <span className="badge badge-todo">Todo</span>
              </div>
            </div>
          </div>
        </section>
      </div>
    </div>
  );
};

const AppContent = () => {
  const { user, loading } = useContext(AuthContext);

  if (loading) {
    return <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100vh', background: 'var(--bg-color)' }}>Loading AgencyDesk...</div>;
  }

  return (
    <Routes>
      <Route path="/login" element={user ? <Navigate to="/" /> : <Login />} />
      <Route path="/" element={<Dashboard />} />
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
