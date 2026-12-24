import { BrowserRouter, Navigate, Route, Routes, useParams } from 'react-router-dom';
import { Layout } from './components/Layout';
import { AuthProvider, useAuth } from './contexts/AuthContext';
import { Approvals } from './pages/Approvals';
import { Home } from './pages/Home';
import { Projects } from './pages/Projects';
import { SignIn } from './pages/SignIn';
import { Tasks } from './pages/Tasks';
import { Team } from './pages/Team';

const OldTaskLink = () => <Navigate to={`/tasks?task=${useParams().id}`} replace />;

const Pages = () => {
  const { loading, isClient } = useAuth();
  if (loading) return <main className="alone" role="status">Loading</main>;
  return (
    <Routes>
      <Route path="/login" element={<SignIn />} />
      <Route element={<Layout />}>
        <Route path="/" element={<Home />} />
        <Route path="/tasks" element={<Tasks />} />
        <Route path="/tasks/:id" element={<OldTaskLink />} />
        <Route path="/projects" element={<Projects />} />
        <Route path="/projects/:id" element={<Tasks />} />
        <Route path="/approvals" element={<Approvals />} />
        {!isClient && <Route path="/team" element={<Team />} />}
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
};

const App = () => (
  <AuthProvider>
    <BrowserRouter>
      <Pages />
    </BrowserRouter>
  </AuthProvider>
);

export default App;
