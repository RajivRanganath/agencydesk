import { Link } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { Loaded, Page } from '../components/Page';
import { TaskTable } from '../components/TaskTable';
import { isDueSoon, isLate } from '../services/format';
import useApi from '../services/useApi';

const LIMIT = 8;

const TaskSection = ({ title, tasks, empty, filter }) => (
  <section>
    <h2>{title} <span className="n">{tasks.length}</span></h2>
    {tasks.length > 0 ? <TaskTable label={title} tasks={tasks.slice(0, LIMIT)} hide={['status']} /> : <p className="notice">{empty}</p>}
    {tasks.length > LIMIT && <p className="more"><Link to={`/tasks?due=${filter}`}>Show all {tasks.length}</Link></p>}
  </section>
);

export const Home = () => {
  const { isClient } = useAuth();
  const tasks = useApi('/tasks/');
  const files = useApi('/files/?status=pending');

  return (
    <Page title="Home">
      <h1 className="sr-only">Home</h1>
      <Loaded of={[tasks, files]} what="tasks and files">
        {() => (
          <div className="home">
            <div>
              <TaskSection title="Overdue" tasks={tasks.data.filter(isLate)} empty="Nothing is overdue." filter="late" />
              <TaskSection title="Due in the next 7 days" tasks={tasks.data.filter(isDueSoon)} empty="Nothing is due in the next 7 days." filter="soon" />
            </div>
            <section>
              <h2>{isClient ? 'Files waiting for your approval' : 'Files waiting for approval'} <span className="n">{files.data.length}</span></h2>
              {files.data.length > 0 ? (
                <ul className="rows">
                  {files.data.map((f) => (
                    <li key={f.id}>
                      <Link className="row-link" to={`/tasks/${f.task_id}#files`}>{f.filename}</Link>
                      {f.is_internal && <span className="internal">Internal</span>}
                      <span className="sub">{f.task_title}, {f.project_name}</span>
                    </li>
                  ))}
                </ul>
              ) : <p className="notice">No files are waiting.</p>}
            </section>
          </div>
        )}
      </Loaded>
    </Page>
  );
};
