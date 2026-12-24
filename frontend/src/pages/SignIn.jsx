import { useEffect, useState } from 'react';
import { Navigate, useLocation } from 'react-router-dom';
import campaign from '../assets/campaign-picture.png';
import cover from '../assets/cover-options.png';
import launch from '../assets/launch-page.png';
import menu from '../assets/menu-page-v2.png';
import photos from '../assets/shop-photos-set-1.png';
import rewards from '../assets/rewards-flow.png';
import { Avatar } from '../components/bits';
import { useAuth } from '../contexts/AuthContext';

const WALL = [menu, cover, rewards, campaign, launch, photos];

export const SignIn = () => {
  const { user, login, demoLogin, demoAccounts, isDemo } = useAuth();
  const location = useLocation();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  useEffect(() => { document.title = 'Sign in | AgencyDesk'; }, []);

  if (user) return <Navigate to={location.state?.from || '/'} replace />;

  const enter = async (action) => {
    setError('');
    setBusy(true);
    try {
      await action();
    } catch (err) {
      setError(err.response?.status === 401
        ? 'That email and password do not match.'
        : 'The server did not answer. Try again in a moment.');
      setBusy(false);
    }
  };

  return (
    <div className="sign-in">
      <main>
        <p className="brand">AgencyDesk</p>
        <h1>Projects, tasks and approvals for agencies and their clients.</h1>
        {error && <p className="late" role="alert">{error}</p>}
        {isDemo ? (
          <section aria-busy={busy}>
            <h2>Open the demo as</h2>
            {demoAccounts.map((a) => (
              <button type="button" key={a.account} disabled={busy} onClick={() => enter(() => demoLogin(a.account))}>
                <Avatar name={a.name} /><span><b>{a.name}</b><small>{a.label}</small><span>{a.description}</span></span>
              </button>
            ))}
            <p className="note" role="status">{busy ? 'Making your copy of the sample data' : 'You get your own copy of the sample data. Change anything you like, nobody else sees it.'}</p>
          </section>
        ) : (
          <form onSubmit={(e) => { e.preventDefault(); enter(() => login(email, password)); }}>
            <label>Email<input type="email" autoComplete="username" required value={email} onChange={(e) => setEmail(e.target.value)} /></label>
            <label>Password<input type="password" autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} /></label>
            <button type="submit" className="primary" disabled={busy}>Sign in</button>
          </form>
        )}
      </main>
      <div className="wall" aria-hidden="true">{WALL.map((src) => <img key={src} src={src} alt="" />)}</div>
    </div>
  );
};
