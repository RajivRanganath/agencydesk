import { Gallery } from '../components/Gallery';
import { Screen } from '../components/Screen';
import { TaskPane } from '../components/TaskPane';
import { useAuth } from '../contexts/AuthContext';
import useApprovals from '../services/useApprovals';
import useOpenTask from '../services/useOpenTask';

export const Approvals = () => {
  const { isClient } = useAuth();
  const { waiting, decided } = useApprovals();
  const { id, open, close, asking, ask } = useOpenTask();
  const all = [...waiting, ...decided];
  const sub = waiting.length === 0 ? 'Nothing is waiting' : `${waiting.length} waiting for ${isClient ? 'you' : 'a decision'}`;
  return (
    <Screen title="Approvals" sub={sub}
      pane={id && <TaskPane key={id} id={id} asking={asking} onAsk={(file) => ask(file)} onClose={close} />}>
      <div className="content">
        {all.length > 0 ? <Gallery files={all} onOpen={open} onAsk={ask} /> : <p className="empty">Files that need a yes from the client show up here.</p>}
      </div>
    </Screen>
  );
};
