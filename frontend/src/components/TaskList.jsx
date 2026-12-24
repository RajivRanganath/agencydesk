import { useSearchParams } from 'react-router-dom';
import { count, isDueSoon, isLate } from '../services/format';
import { useAuth } from '../contexts/AuthContext';
import { TaskTable } from './TaskTable';

const STATUS_FILTERS = {
  open: ['Not done', (t) => t.status !== 'done'],
  todo: ['To do', (t) => t.status === 'todo'],
  in_progress: ['In progress', (t) => t.status === 'in_progress'],
  done: ['Done', (t) => t.status === 'done'],
  all: ['All', () => true],
};
const DUE_FILTERS = {
  any: ['Any time', () => true],
  late: ['Overdue', isLate],
  soon: ['Next 7 days', isDueSoon],
};

/** Unique [value, name] pairs, sorted by name. */
const choices = (tasks, value, name) =>
  [...new Map(tasks.filter((t) => t[value]).map((t) => [t[value], t[name]]))].sort((a, b) => a[1].localeCompare(b[1]));

const Filter = ({ label, value, onChange, children }) => (
  <label>{label}<select value={value} onChange={(e) => onChange(e.target.value)}>{children}</select></label>
);

/** Task table with filters and sorting. Filters live in the address, so they survive refresh and back. */
export const TaskList = ({ tasks, inProject = false }) => {
  const { user, isClient } = useAuth();
  const [params, setParams] = useSearchParams();
  const get = (key, fallback) => params.get(key) || fallback;
  const set = (key, fallback) => (value) => setParams((old) => {
    const next = new URLSearchParams(old);
    if (value === fallback) next.delete(key); else next.set(key, value);
    return next;
  }, { replace: true });

  const status = get('status', 'open');
  const due = get('due', 'any');
  const project = get('project', '');
  const person = get('assignee', '');
  const sort = get('sort', 'asc');

  const shown = tasks
    .filter(STATUS_FILTERS[status]?.[1] ?? (() => true))
    .filter(DUE_FILTERS[due]?.[1] ?? (() => true))
    .filter((t) => !project || t.project_id === project)
    .filter((t) => !person || (person === 'none' ? !t.assignee_id : t.assignee_id === person))
    .sort((a, b) => {
      // Tasks without a date always go last
      if (!a.due_date || !b.due_date) return !a.due_date - !b.due_date;
      return a.due_date.localeCompare(b.due_date) * (sort === 'asc' ? 1 : -1);
    });
  const late = shown.filter(isLate).length;
  const filtered = ['status', 'due', 'project', 'assignee'].some((key) => params.has(key));

  return (
    <>
      <div className="filters">
        {!inProject && (
          <Filter label="Project" value={project} onChange={set('project', '')}>
            <option value="">All</option>
            {choices(tasks, 'project_id', 'project_name').map(([id, name]) => <option key={id} value={id}>{name}</option>)}
          </Filter>
        )}
        <Filter label="Assignee" value={person} onChange={set('assignee', '')}>
          <option value="">Anyone</option>
          {!isClient && <option value={user.id}>Me</option>}
          {choices(tasks, 'assignee_id', 'assignee_name').filter(([id]) => id !== user.id)
            .map(([id, name]) => <option key={id} value={id}>{name}</option>)}
          <option value="none">Unassigned</option>
        </Filter>
        <Filter label="Status" value={status} onChange={set('status', 'open')}>
          {Object.entries(STATUS_FILTERS).map(([key, [name]]) => <option key={key} value={key}>{name}</option>)}
        </Filter>
        <Filter label="Due" value={due} onChange={set('due', 'any')}>
          {Object.entries(DUE_FILTERS).map(([key, [name]]) => <option key={key} value={key}>{name}</option>)}
        </Filter>
        {filtered && <button type="button" className="link" onClick={() => setParams({}, { replace: true })}>Clear filters</button>}
        <span className="total" role="status">{count(shown.length, 'task')}{late > 0 && `, ${late} overdue`}</span>
      </div>
      {shown.length > 0 ? (
        <TaskTable label="Tasks" tasks={shown} hide={inProject ? ['project'] : []} sort={sort}
          onSort={() => set('sort', 'asc')(sort === 'asc' ? 'desc' : 'asc')} />
      ) : (
        <p className="notice">{filtered ? 'No tasks match these filters.' : 'No open tasks.'}</p>
      )}
    </>
  );
};
