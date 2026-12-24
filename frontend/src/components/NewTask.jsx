import { useEffect, useRef, useState } from 'react';
import { useAuth } from '../contexts/AuthContext';
import { useWorkspace } from '../contexts/WorkspaceContext';
import { today } from '../services/format';
import { staffFor } from '../services/people';

export const NewTask = ({ projectId, onClose, onAdded }) => {
  const { user } = useAuth();
  const { projects, team, addTask } = useWorkspace();
  const [form, setForm] = useState({
    title: '', project_id: projectId || projects[0]?.id || '', assignee_id: user.id, due_date: today(3), is_internal: false,
  });
  const [busy, setBusy] = useState(false);
  const title = useRef(null);
  useEffect(() => title.current.focus(), []);

  const people = staffFor(team, form.project_id);
  const assignee = people.some((p) => p.user_id === form.assignee_id) ? form.assignee_id : '';
  const set = (key) => (e) => setForm({ ...form, [key]: e.target.type === 'checkbox' ? e.target.checked : e.target.value });

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    const task = await addTask({ ...form, title: form.title.trim(), assignee_id: assignee || null, due_date: form.due_date || null });
    setBusy(false);
    if (task) onAdded(task);
  };

  return (
    <form className="new-task" onSubmit={submit} onKeyDown={(e) => { if (e.key === 'Escape') { e.stopPropagation(); onClose(); } }}>
      <input ref={title} className="title" placeholder="What needs doing?" aria-label="Task name" maxLength={200} autoComplete="off" value={form.title} onChange={set('title')} />
      <div>
        <select aria-label="Project" value={form.project_id} onChange={set('project_id')}>
          {projects.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
        </select>
        <select aria-label="Assignee" value={assignee} onChange={set('assignee_id')}>
          {people.map((p) => <option key={p.user_id} value={p.user_id}>{p.full_name}</option>)}
          <option value="">Nobody yet</option>
        </select>
        <input type="date" aria-label="Due date" value={form.due_date} onChange={set('due_date')} />
        <label className="check"><input type="checkbox" checked={form.is_internal} onChange={set('is_internal')} />Hide from client</label>
        <span className="end">
          <button type="button" className="quiet" onClick={onClose}>Cancel</button>
          <button type="submit" className="primary" disabled={busy || !form.title.trim()}>Add task</button>
        </span>
      </div>
    </form>
  );
};
