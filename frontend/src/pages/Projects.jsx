import { Link, useParams } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { Loaded, Page } from '../components/Page';
import { TaskList } from '../components/TaskList';
import { count, hours, isLate } from '../services/format';
import useApi from '../services/useApi';

const progress = (tasks) => ({
  total: tasks.length,
  done: tasks.filter((t) => t.status === 'done').length,
  late: tasks.filter(isLate).length,
});

export const Projects = () => {
  const projects = useApi('/projects/');
  const tasks = useApi('/tasks/');
  return (
    <Page title="Projects">
      <h1>Projects</h1>
      <Loaded of={[projects, tasks]} what="projects">
        {() => (projects.data.length === 0 ? <p className="notice">You are not on any projects in this agency.</p> : (
          <table className="projects">
            <thead>
              <tr>
                <th scope="col">Project</th>
                <th scope="col" className="col-project">Client</th>
                <th scope="col">Done</th>
                <th scope="col" className="col-late">Overdue</th>
              </tr>
            </thead>
            <tbody>
              {projects.data.map((p) => {
                const { total, done, late } = progress(tasks.data.filter((t) => t.project_id === p.id));
                return (
                  <tr key={p.id}>
                    <td>
                      <Link className="row-link" to={`/projects/${p.id}`}>{p.name}</Link>
                      <span className="small-only">{p.client_name}</span>
                    </td>
                    <td className="col-project">{p.client_name}</td>
                    <td className="col-progress">
                      <progress max={total || 1} value={done} aria-hidden="true" /> {done} of {total}
                    </td>
                    <td className="col-late">{late > 0 ? <span className="late">{late}</span> : <span className="muted">None</span>}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        ))}
      </Loaded>
    </Page>
  );
};

export const Project = () => {
  const { id } = useParams();
  const { isClient } = useAuth();
  const projects = useApi('/projects/');
  const tasks = useApi(`/tasks/?project_id=${encodeURIComponent(id)}`);
  const stats = useApi(`/dashboard/${encodeURIComponent(id)}`);
  const project = projects.data?.find((p) => p.id === id);

  return (
    <Page title={project?.name || 'Project'}>
      <Loaded of={[projects, tasks, stats]} what="the project">
        {() => {
          const { total, done } = progress(tasks.data);
          return (
            <>
              <p className="crumb"><Link to="/projects">Projects</Link></p>
              <h1>{project.name}</h1>
              <p className="facts-line">
                For {project.client_name}. {done} of {count(total, 'task')} done
                {!isClient && `, ${hours(Math.round(stats.data.total_hours_logged * 60))} logged`}.
              </p>
              <TaskList tasks={tasks.data} inProject />
            </>
          );
        }}
      </Loaded>
    </Page>
  );
};
