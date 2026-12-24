import { useState } from 'react';
import { useAuth } from '../contexts/AuthContext';
import { useWorkspace } from '../contexts/WorkspaceContext';
import { byDue, STATUS } from '../services/format';
import { Avatar, Due, ProjectName } from './bits';
import { Thumb } from './FilePreview';
import { Lock, StatusIcon } from './icons';

const Card = ({ task, file, selected, onOpen, drag }) => (
  <button type="button" className={selected ? 'card selected' : 'card'} onClick={() => onOpen(task.id)} {...drag}>
    {file && <Thumb file={file} />}
    <span className="card-body">
      <ProjectName id={task.project_id} />
      <span className="name">{task.title}</span>
      <span className="card-foot"><Due task={task} />{task.is_internal && <span className="lock" title="Hidden from the client"><Lock /></span>}<Avatar name={task.assignee_name} /></span>
    </span>
  </button>
);

/** One column per status. Staff can drag cards; everyone can open them. */
export const Board = ({ tasks, selected, onOpen }) => {
  const { isClient } = useAuth();
  const { files, changeTask } = useWorkspace();
  const [dragged, setDragged] = useState(null);
  const [over, setOver] = useState(null);
  const stop = () => { setDragged(null); setOver(null); };

  // An internal task cannot wait for a client who does not see it
  const allowed = (status) => dragged && dragged.status !== status && !(dragged.is_internal && status === 'client_review');

  return (
    <div className="board">
      {Object.entries(STATUS).map(([status, name]) => {
        const here = tasks.filter((t) => t.status === status).sort(status === 'done' ? (a, b) => byDue(b, a) : byDue);
        return (
          <section key={status} className={over === status ? 'column over' : 'column'} aria-label={name}
            onDragOver={(e) => { if (allowed(status)) { e.preventDefault(); setOver(status); } }}
            onDragLeave={(e) => { if (!e.currentTarget.contains(e.relatedTarget)) setOver(null); }}
            onDrop={(e) => { e.preventDefault(); if (allowed(status)) changeTask(dragged, { status }); stop(); }}>
            <h2><StatusIcon status={status} />{name} <i>{here.length}</i></h2>
            {here.map((t) => (
              <Card key={t.id} task={t} selected={t.id === selected} onOpen={onOpen}
                file={files.find((f) => f.task_id === t.id && f.status === 'pending' && !f.is_internal)}
                drag={isClient ? {} : {
                  draggable: true,
                  onDragStart: (e) => { e.dataTransfer.setData('text/plain', t.title); e.dataTransfer.effectAllowed = 'move'; setDragged(t); },
                  onDragEnd: stop,
                }} />
            ))}
          </section>
        );
      })}
    </div>
  );
};
