import { Navigate, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { useWorkspace, WorkspaceProvider } from '../contexts/WorkspaceContext';
import { isOpen, ROLE } from '../services/format';
import { useDark } from '../services/theme';
import { Avatar, Dot, Menu } from './bits';
import { Moon, Sun, UpDown } from './icons';
import { Toast } from './Toast';

const AgencySwitch = () => {
  const { agency, memberships, switchAgency } = useAuth();
  const navigate = useNavigate();
  const face = <><b aria-hidden="true">{agency.agency_name[0]}</b><span className="cut">{agency.agency_name}</span></>;
  if (memberships.length < 2) return <div className="agency">{face}</div>;
  return (
    <Menu className="agency" label={`Agency: ${agency.agency_name}. Change agency`} button={<>{face}<UpDown /></>}>
      {(close) => memberships.map((m) => (
        <button type="button" key={m.agency_id} onClick={() => { close(); navigate('/'); switchAgency(m.agency_id); }}>{m.agency_name}</button>
      ))}
    </Menu>
  );
};

/** Sign out, and in the demo also a quick way to look at the same data as someone else. */
const Account = ({ small }) => {
  const { user, agency, demoAccounts, demoLogin, logout } = useAuth();
  const navigate = useNavigate();
  const others = demoAccounts.filter((a) => a.name !== user.full_name);
  const face = small ? <Avatar name={user.full_name} />
    : <><Avatar name={user.full_name} /><span className="cut">{user.full_name}<small>{ROLE[agency.role]}</small></span></>;
  return (
    <Menu className="account" up={!small} label={`${user.full_name}, ${ROLE[agency.role]}. Account`} button={face}>
      {(close) => (
        <>
          {others.length > 0 && <p>See the same data as</p>}
          {others.map((a) => (
            <button type="button" key={a.account} onClick={async () => { close(); await demoLogin(a.account).then(() => navigate('/')).catch(() => {}); }}>
              <Avatar name={a.name} /><span>{a.name}<small>{a.label}</small></span>
            </button>
          ))}
          <button type="button" className="sign-out" onClick={logout}>Sign out</button>
        </>
      )}
    </Menu>
  );
};

const DarkButton = () => {
  const [dark, toggle] = useDark();
  return <button type="button" className="icon" onClick={toggle} aria-label={dark ? 'Use light colors' : 'Use dark colors'}>{dark ? <Sun /> : <Moon />}</button>;
};

const Shell = () => {
  const { isClient } = useAuth();
  const { ready, failed, reload, projects, tasks, files } = useWorkspace();
  const open = ready ? tasks.filter(isOpen).length : '';
  const waiting = ready ? files.filter((f) => f.status === 'pending' && !f.is_internal).length : '';
  const links = (
    <>
      <NavLink to="/" end>Home</NavLink>
      <NavLink to="/tasks">Tasks<i>{open}</i></NavLink>
      <NavLink to="/projects" end>Projects</NavLink>
      <NavLink to="/approvals">Approvals<i>{waiting || ''}</i></NavLink>
      {!isClient && <NavLink to="/team">Team</NavLink>}
    </>
  );
  return (
    <div className="app">
      <a className="skip" href="#main">Skip to content</a>
      <div className="side">
        <p className="brand">AgencyDesk</p>
        <AgencySwitch />
        <nav aria-label="Main">{links}</nav>
        {ready && projects.length > 0 && (
          <nav aria-label="Projects">
            <p>Projects</p>
            {projects.map((p) => <NavLink key={p.id} to={`/projects/${p.id}`}><Dot project={p} onSidebar /><span className="cut">{p.name}</span></NavLink>)}
          </nav>
        )}
        <div className="me"><Account /><DarkButton /></div>
      </div>
      <div className="phone-top"><AgencySwitch /><DarkButton /><Account small /></div>
      {ready ? <Outlet /> : (
        <main className="screen"><p className="empty" role="status">
          {failed ? <>Could not load your work. <button type="button" className="text" onClick={reload}>Try again</button></> : 'Loading'}
        </p></main>
      )}
      <nav className="phone-tabs" aria-label="Main">{links}</nav>
      <Toast />
    </div>
  );
};

export const Layout = () => {
  const { user, agency, logout } = useAuth();
  const location = useLocation();

  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname + location.search }} />;
  if (!agency) {
    return (
      <main className="alone">
        <p>Your account is not part of any agency yet. <button type="button" className="text" onClick={logout}>Sign out</button></p>
      </main>
    );
  }
  // The key starts everything fresh when the person or the agency changes
  return <WorkspaceProvider key={`${user.id} ${agency.agency_id}`}><Shell /></WorkspaceProvider>;
};
