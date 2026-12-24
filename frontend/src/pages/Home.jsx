import { Link, useNavigate } from 'react-router-dom';
import { ProjectName } from '../components/bits';
import { Thumb } from '../components/FilePreview';
import { Gallery } from '../components/Gallery';
import { Screen } from '../components/Screen';
import { RowGroup } from '../components/TaskRows';
import { useAuth } from '../contexts/AuthContext';
import { useWorkspace } from '../contexts/WorkspaceContext';
import { byDue, dueSummary, isDueSoon, isLate, isOpen } from '../services/format';
import useApprovals from '../services/useApprovals';

const date = () => new Date().toLocaleDateString('en-GB', { weekday: 'long', day: 'numeric', month: 'long' }).replace(',', '');

/** What the agency still has to do for this client, after the files that wait for the client. */
const ClientHome = () => {
  const { tasks } = useWorkspace();
  const { waiting } = useApprovals();
  const navigate = useNavigate();
  const openTask = (id) => navigate(`/tasks?task=${id}`);
  return (
    <Screen title={date()} sub={waiting.length > 0 ? `${waiting.length} waiting for you` : 'Nothing is waiting for you'}>
      <div className="content home">
        {waiting.length > 0 && <Gallery files={waiting} onOpen={openTask} onAsk={(file, task) => navigate(`/approvals?task=${task}&ask=${file}`)} />}
        <div className="rows"><RowGroup title="Being worked on" tasks={tasks.filter((t) => isOpen(t) && t.status !== 'client_review').sort(byDue)} onOpen={openTask} /></div>
      </div>
    </Screen>
  );
};

const StaffHome = () => {
  const { user } = useAuth();
  const { tasks } = useWorkspace();
  const { waiting } = useApprovals();
  const navigate = useNavigate();
  const openTask = (id) => navigate(`/tasks?task=${id}`);
  const open = tasks.filter(isOpen).sort(byDue);
  const mine = open.filter((t) => t.assignee_id === user.id);
  const others = open.filter((t) => t.assignee_id !== user.id);
  return (
    <Screen title={date()} sub={dueSummary(tasks)}
      pane={(
        <aside className="pane beside" aria-label="With the client">
          <div className="scroll">
            <h2>With the client <i>{waiting.length}</i></h2>
            {waiting.length === 0 && <p className="empty">No files are waiting for a client.</p>}
            {waiting.map((f) => (
              <Link key={f.id} className="preview" to={`/approvals?task=${f.task_id}`}><Thumb file={f} /><span className="name">{f.task_title}</span><ProjectName id={f.project_id} /></Link>
            ))}
          </div>
        </aside>
      )}>
      <div className="content home">
        <div className="rows">
          <RowGroup title="Yours" tasks={mine} onOpen={openTask} />
          {mine.length === 0 && <section className="group"><h2>Yours</h2><p className="empty">Nothing is on your list.</p></section>}
          <RowGroup title="Late, with others" tasks={others.filter(isLate)} onOpen={openTask} />
          <RowGroup title="Next 7 days, with others" tasks={others.filter(isDueSoon)} onOpen={openTask} />
        </div>
      </div>
    </Screen>
  );
};

export const Home = () => (useAuth().isClient ? <ClientHome /> : <StaffHome />);
