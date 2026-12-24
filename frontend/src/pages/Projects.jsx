import { Link } from 'react-router-dom';
import { Avatar } from '../components/bits';
import { Thumb } from '../components/FilePreview';
import { Screen } from '../components/Screen';
import { useAuth } from '../contexts/AuthContext';
import { useWorkspace } from '../contexts/WorkspaceContext';
import { projectColor } from '../services/colors';
import { count, hours, isLate, isOpen } from '../services/format';
import useApi from '../services/useApi';

const Hours = ({ project }) => {
  const stats = useApi(`/dashboard/${project.id}`);
  return <span className="spent">{stats.data && `${hours(Math.round(stats.data.total_hours_logged * 60))} spent`}</span>;
};

const ProjectRow = ({ project }) => {
  const { isClient } = useAuth();
  const { tasks, files } = useWorkspace();
  const mine = tasks.filter((t) => t.project_id === project.id);
  const done = mine.filter((t) => !isOpen(t)).length;
  const late = mine.filter(isLate).length;
  const cover = files.filter((f) => f.project_id === project.id && !f.is_internal).sort((a, b) => (b.status === 'pending') - (a.status === 'pending'))[0];
  const people = [...new Set(mine.map((t) => t.assignee_name).filter(Boolean))].sort();
  return (
    <Link className="project-row" to={`/projects/${project.id}`}>
      <span className="cover" style={{ background: projectColor(project) }}>{cover ? <Thumb file={cover} /> : project.name[0]}</span>
      <span className="who"><b className="cut">{project.name}</b><span className="cut">{project.client_name}</span></span>
      <span className="progress">
        <span className="bar"><i style={{ width: `${mine.length ? (done / mine.length) * 100 : 0}%`, background: projectColor(project) }} /></span>
        {done} of {count(mine.length, 'task')} done
      </span>
      <span className={late ? 'due late' : 'due'}>{late ? `${late} late` : 'On time'}</span>
      {!isClient && <Hours project={project} />}
      <span className="faces">{people.map((name) => <Avatar key={name} name={name} />)}</span>
    </Link>
  );
};

export const Projects = () => {
  const { projects } = useWorkspace();
  return (
    <Screen title="Projects" sub={count(projects.length, 'project')}>
      <div className="content">
        {projects.length > 0 ? projects.map((p) => <ProjectRow key={p.id} project={p} />) : <p className="empty">You are not on any projects in this agency.</p>}
      </div>
    </Screen>
  );
};
