import { useState } from 'react';
import { Navigate, useLocation } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { Page } from '../components/Page';

export const SignIn = () => {
  const { user, login, demoAccounts, isDemo } = useAuth();
  const location = useLocation();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  if (user) return <Navigate to={location.state?.from || '/'} replace />;

  const signIn = async (accountEmail, accountPassword) => {
    setError('');
    setBusy(true);
    try {
      await login(accountEmail, accountPassword);
    } catch (err) {
      setError(err.response?.status === 401
        ? 'That email and password do not match.'
        : 'The server did not answer. Try again in a moment.');
      setBusy(false);
    }
  };

  return (
    <Page title="Sign in">
      <main className="sign-in">
        <h1>AgencyDesk</h1>
        <p>Projects, tasks and approvals for agencies and their clients.</p>
        {error && <p className="error" role="alert">{error}</p>}
        {isDemo && (
          <section>
            <h2>Open the demo as</h2>
            <ul className="accounts">
              {demoAccounts.map((a) => (
                <li key={a.email}>
                  <button type="button" className="link" disabled={busy} onClick={() => signIn(a.email, a.password)}>{a.label}</button>
                  <span>{a.description}</span>
                </li>
              ))}
            </ul>
          </section>
        )}
        <section>
          <h2>{isDemo ? 'Or use an email and password' : 'Sign in'}</h2>
          <form onSubmit={(e) => { e.preventDefault(); signIn(email, password); }}>
            <label>Email<input type="email" autoComplete="username" required value={email} onChange={(e) => setEmail(e.target.value)} /></label>
            <label>Password<input type="password" autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} /></label>
            <button type="submit" disabled={busy}>Sign in</button>
          </form>
        </section>
      </main>
    </Page>
  );
};
