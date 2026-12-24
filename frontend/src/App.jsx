import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { Layout } from './components/Layout';
import { AuthProvider, useAuth } from './contexts/AuthContext';
import { Home } from './pages/Home';
import { Project, Projects } from './pages/Projects';
import { SignIn } from './pages/SignIn';
import { Task } from './pages/Task';
import { Tasks } from './pages/Tasks';
import { Team } from './pages/Team';

const Pages = () => {
  const { loading, isClient } = useAuth();
  if (loading) return <p className="notice wrap" role="status">Loading</p>;
  return (
    <Routes>
      <Route path="/login" element={<SignIn />} />
      <Route element={<Layout />}>
        <Route path="/" element={<Home />} />
        <Route path="/tasks" element={<Tasks />} />
        <Route path="/tasks/:id" element={<Task />} />
        <Route path="/projects" element={<Projects />} />
        <Route path="/projects/:id" element={<Project />} />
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
