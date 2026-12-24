import { useWorkspace } from '../contexts/WorkspaceContext';
import { byDue } from './format';

const isWaiting = (file) => file.status === 'pending';

/** Files the client can see: the ones that wait for a decision first, most urgent task first. */
export default function useApprovals() {
  const { files, tasks } = useWorkspace();
  const due = (file) => tasks.find((t) => t.id === file.task_id) || {};
  const shown = files.filter((f) => !f.is_internal && !due(f).is_internal);
  return {
    waiting: shown.filter(isWaiting).sort((a, b) => byDue(due(a), due(b))),
    decided: shown.filter((f) => !isWaiting(f)).sort((a, b) => byDue(due(b), due(a))),
  };
}
