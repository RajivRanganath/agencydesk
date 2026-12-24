import { useState } from 'react';
import { Navigate, useParams } from 'react-router-dom';
import { Avatar } from '../components/bits';
import { Board } from '../components/Board';
import { NewTask } from '../components/NewTask';
import { Screen } from '../components/Screen';
import { TaskPane } from '../components/TaskPane';
import { TaskRows } from '../components/TaskRows';
import { useAuth } from '../contexts/AuthContext';
import { useWorkspace } from '../contexts/WorkspaceContext';
import { byDue, dueSummary, isOpen } from '../services/format';
import useMedia from '../services/useMedia';
import useOpenTask from '../services/useOpenTask';

const People = ({ tasks, person, onPick }) => {
  const people = [...new Map(tasks.filter((t) => t.assignee_id).map((t) => [t.assignee_id, t.assignee_name]))]
    .sort((a, b) => a[1].localeCompare(b[1]));
  if (people.length < 2) return null;
  return (
    <div className={person ? 'people filtered' : 'people'} role="group" aria-label="Show one person's tasks">
      {people.map(([id, name]) => (
        <button type="button" key={id} aria-pressed={person === id} onClick={() => onPick(person === id ? null : id)}><Avatar name={name} /></button>
      ))}
    </div>
  );
};

/** All tasks, or the tasks of one project, as a list or a board. */
export const Tasks = () => {
  const { id: projectId } = useParams();
  const { isClient } = useAuth();
  const { projects, tasks } = useWorkspace();
  const { id, params, change, open, close, asking, ask } = useOpenTask();
  const [adding, setAdding] = useState(false);
  const roomForPane = useMedia('(min-width: 1121px)');

  const project = projects.find((p) => p.id === projectId);
  if (projectId && !project) return <Navigate to="/projects" replace />;

  const board = params.get('view') === 'board';
  const person = params.get('person');
  const here = tasks.filter((t) => !project || t.project_id === project.id);
  const shown = here.filter((t) => !person || t.assignee_id === person);
  // On a large screen the list always has a task open beside it
  const first = !board && roomForPane ? (shown.filter(isOpen).sort(byDue)[0] || shown[0])?.id : null;
  const selected = id || first;

  return (
    <Screen title={project ? project.name : 'Tasks'} sub={dueSummary(shown)}
      pane={selected && <TaskPane key={selected} id={selected} asking={asking} onAsk={(file) => ask(file, selected)} onClose={close} />}
      tools={(
        <div className="tools">
          <People tasks={here} person={person} onPick={(p) => change({ person: p, task: null, ask: null })} />
          <div className="switch" role="group" aria-label="View">
            <button type="button" aria-pressed={!board} onClick={() => change({ view: null, task: null, ask: null })}>List</button>
            <button type="button" aria-pressed={board} onClick={() => change({ view: 'board', task: null, ask: null })}>Board</button>
          </div>
          {!isClient && projects.length > 0 && <button type="button" className="primary" onClick={() => setAdding(true)}>New task</button>}
        </div>
      )}>
      {adding && <NewTask key={projectId} projectId={projectId} onClose={() => setAdding(false)} onAdded={(t) => { setAdding(false); change({ task: t.id, person: null }); }} />}
      <div className="content">
        {board
          ? <Board tasks={shown} selected={selected} onOpen={open} />
          : <TaskRows tasks={shown} selected={roomForPane ? selected : null} onOpen={open} oneProject={!!project} />}
      </div>
    </Screen>
  );
};
