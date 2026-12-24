import { useState } from 'react';
import { byDue, isDueSoon, isLate, isOpen } from '../services/format';
import { Avatar, Due, ProjectName } from './bits';
import { Lock, StatusIcon } from './icons';

const FEW = 4;

export const TaskRow = ({ task, selected, onOpen }) => (
  <button type="button" className={`row${selected ? ' selected' : ''}${isOpen(task) ? '' : ' finished'}`}
    aria-current={selected || undefined} onClick={() => onOpen(task.id)}>
    <StatusIcon status={task.status} />
    <span className="name cut">{task.title}</span>
    <span className="lock">{task.is_internal && <span title="Hidden from the client"><Lock /><span className="sr-only">Hidden from the client</span></span>}</span>
    <ProjectName id={task.project_id} />
    <Due task={task} />
    <Avatar name={task.assignee_name} />
  </button>
);

export const RowGroup = ({ title, tasks, total = tasks.length, children, ...rows }) => (tasks.length === 0 ? null : (
  <section className="group">
    <h2>{title} <i>{total}</i></h2>
    {tasks.map((t) => <TaskRow key={t.id} task={t} selected={t.id === rows.selected} onOpen={rows.onOpen} />)}
    {children}
  </section>
));

/** All tasks, grouped by when they are due. The arrow keys move between them. */
export const TaskRows = ({ tasks, selected, onOpen, oneProject }) => {
  const [allDone, setAllDone] = useState(false);
  const open = tasks.filter(isOpen).sort(byDue);
  const done = tasks.filter((t) => !isOpen(t)).sort((a, b) => byDue(b, a));
  const rest = open.filter((t) => !isLate(t) && !isDueSoon(t));
  const rows = { selected, onOpen };

  const onKeyDown = (e) => {
    if (e.key !== 'ArrowDown' && e.key !== 'ArrowUp') return;
    const all = [...e.currentTarget.querySelectorAll('.row')];
    const next = all[all.indexOf(e.target.closest('.row')) + (e.key === 'ArrowDown' ? 1 : -1)];
    if (next) { e.preventDefault(); next.focus(); next.click(); }
  };

  if (tasks.length === 0) return <p className="empty">No tasks here yet.</p>;
  return (
    <div className={oneProject ? 'rows one-project' : 'rows'} onKeyDown={onKeyDown}>
      <RowGroup title="Late" tasks={open.filter(isLate)} {...rows} />
      <RowGroup title="Next 7 days" tasks={open.filter(isDueSoon)} {...rows} />
      <RowGroup title="Later" tasks={rest} {...rows} />
      <RowGroup title="Done" tasks={allDone ? done : done.slice(0, FEW)} total={done.length} {...rows}>
        {!allDone && done.length > FEW && <button type="button" className="more" onClick={() => setAllDone(true)}>Show all {done.length}</button>}
      </RowGroup>
    </div>
  );
};
