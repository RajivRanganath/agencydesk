import { Navigate, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { ROLE } from '../services/format';

const AgencySwitcher = () => {
  const { agency, memberships, switchAgency } = useAuth();
  const navigate = useNavigate();
  const change = (e) => {
    navigate('/');
    switchAgency(e.target.value);
  };
  return (
    <div className="agency">
      <label htmlFor="agency">Agency</label>
      {memberships.length > 1 ? (
        <select id="agency" value={agency.agency_id} onChange={change}>
          {memberships.map((m) => <option key={m.agency_id} value={m.agency_id}>{m.agency_name}</option>)}
        </select>
      ) : <strong id="agency">{agency.agency_name}</strong>}
    </div>
  );
};

export const Layout = () => {
  const { user, agency, isClient, isDemo, logout } = useAuth();
  const location = useLocation();

  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname + location.search }} />;
  if (!agency) {
    return (
      <main className="wrap">
        <p className="notice">
          Your account is not part of any agency yet. <button type="button" className="link" onClick={logout}>Sign out</button>
        </p>
      </main>
    );
  }

  return (
    <>
      <a className="skip" href="#main">Skip to content</a>
      <header className="top">
        <div className="wrap">
          <AgencySwitcher />
          <nav aria-label="Main">
            <NavLink to="/" end>Home</NavLink>
            <NavLink to="/tasks">Tasks</NavLink>
            <NavLink to="/projects">Projects</NavLink>
            {!isClient && <NavLink to="/team">Team</NavLink>}
          </nav>
          <div className="who">
            <span>{user.full_name}, {ROLE[agency.role].toLowerCase()}</span>
            <button type="button" className="link" onClick={logout}>Sign out</button>
          </div>
        </div>
      </header>
      {/* The key starts every page fresh when the agency changes */}
      <main id="main" className="wrap" key={agency.agency_id} tabIndex={-1}>
        <Outlet />
      </main>
      {isDemo && (
        <footer className="wrap">AgencyDesk demo with sample data. Other visitors can change it too. It resets every few hours.</footer>
      )}
    </>
  );
};
