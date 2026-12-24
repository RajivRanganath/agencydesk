import { Link } from 'react-router-dom';
import { isLate, lateText, daysUntil, shortDate, STATUS } from '../services/format';

export const Due = ({ task }) => {
  if (!task.due_date) return <span className="muted">No date</span>;
  if (isLate(task)) return (
    <span className="late">{shortDate(task.due_date)}<span className="days"><span className="comma">, </span>{lateText(task.due_date)}</span></span>
  );
  if (task.status !== 'done' && daysUntil(task.due_date) === 0) return 'Today';
  return shortDate(task.due_date);
};

/** hide: columns to leave out, "project" or "status". sort and onSort: makes the due date heading a button. */
export const TaskTable = ({ tasks, hide = [], sort, onSort, label }) => (
  <table className="tasks" aria-label={label}>
    <thead>
      <tr>
        <th scope="col">Task</th>
        {!hide.includes('project') && <th scope="col" className="col-project">Project</th>}
        <th scope="col" className="col-person">Assignee</th>
        {onSort ? (
          <th scope="col" className="col-due" aria-sort={sort === 'asc' ? 'ascending' : 'descending'}>
            <button type="button" className="link" onClick={onSort}>
              Due <span aria-hidden="true">{sort === 'asc' ? '↑' : '↓'}</span>
            </button>
          </th>
        ) : <th scope="col" className="col-due">Due</th>}
        {!hide.includes('status') && <th scope="col" className="col-status">Status</th>}
      </tr>
    </thead>
    <tbody>
      {tasks.map((t) => (
        <tr key={t.id} className={t.status === 'done' ? 'done' : undefined}>
          <td>
            <Link className="row-link" to={`/tasks/${t.id}`}>{t.title}</Link>
            {t.is_internal && <span className="internal">Internal</span>}
            <span className="small-only">
              {[!hide.includes('project') && t.project_name, t.assignee_name || 'Unassigned'].filter(Boolean).join(', ')}
            </span>
          </td>
          {!hide.includes('project') && <td className="col-project">{t.project_name}</td>}
          <td className="col-person">{t.assignee_name || <span className="muted">Unassigned</span>}</td>
          <td className="col-due"><Due task={t} /></td>
          {!hide.includes('status') && <td className="col-status">{STATUS[t.status]}</td>}
        </tr>
      ))}
    </tbody>
  </table>
);
