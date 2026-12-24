import { useId, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { Loaded, Page } from '../components/Page';
import { Due } from '../components/TaskTable';
import api from '../services/api';
import { dateTime, FILE_STATUS, hours, shortDate, STATUS, today } from '../services/format';
import useApi from '../services/useApi';

/** Runs a save, remembers whether it is busy and what to tell the user about it. */
const useSave = () => {
  const [state, setState] = useState({});
  const save = async (action, done = '') => {
    setState({ busy: true });
    try {
      await action();
      setState({ message: done });
      return true;
    } catch (err) {
      const detail = err.response?.data?.detail;
      setState({ failed: typeof detail === 'string' ? `Not saved. ${detail}.` : 'Not saved. Try again.' });
      return false;
    }
  };
  const note = state.failed
    ? <span className="error" role="alert">{state.failed}</span>
    : <span className="muted" role="status">{state.message}</span>;
  return { save, busy: !!state.busy, note };
};

const Facts = ({ task, onChange }) => {
  const { isClient } = useAuth();
  const { save, busy, note } = useSave();
  const statusId = useId();
  const change = (e) => {
    const status = e.target.value;
    save(async () => { await api.patch(`/tasks/${task.id}`, { status }); onChange(); }, 'Saved');
  };
  return (
    <dl className="facts">
      <dt>{isClient ? 'Status' : <label htmlFor={statusId}>Status</label>}</dt>
      <dd>
        {isClient ? STATUS[task.status] : (
          <>
            <select id={statusId} value={task.status} onChange={change} disabled={busy}>
              {Object.entries(STATUS).map(([key, name]) => <option key={key} value={key}>{name}</option>)}
            </select> {note}
          </>
        )}
      </dd>
      <dt>Due</dt><dd><Due task={task} /></dd>
      <dt>Assignee</dt><dd>{task.assignee_name || <span className="muted">Unassigned</span>}</dd>
      <dt>Priority</dt><dd className="cap">{task.priority}</dd>
      {!isClient && <><dt>Client can see it</dt><dd>{task.is_internal ? 'No, internal' : 'Yes'}</dd></>}
    </dl>
  );
};

const FileRow = ({ file, onChange }) => {
  const { save, busy, note } = useSave();
  const setStatus = (status) => save(async () => { await api.put(`/files/${file.id}/status`, { status }); onChange(); });
  return (
    <li>
      <div>
        <strong>{file.filename}</strong>{file.is_internal && <span className="internal">Internal</span>}
        <span className="sub">{FILE_STATUS[file.status]}, added by {file.uploaded_by_name}</span>
      </div>
      <div className="actions">
        {file.status !== 'approved' && <button type="button" className="plain" disabled={busy} aria-label={`Approve ${file.filename}`} onClick={() => setStatus('approved')}>Approve</button>}
        {file.status === 'pending' && <button type="button" className="plain" disabled={busy} aria-label={`Ask for changes to ${file.filename}`} onClick={() => setStatus('needs_changes')}>Ask for changes</button>}
        {note}
      </div>
    </li>
  );
};

const Files = ({ task, files }) => {
  const { isDemo } = useAuth();
  const { save, busy, note } = useSave();
  const upload = (e) => {
    const input = e.target;
    if (!input.files[0]) return;
    const form = new FormData();
    form.append('file', input.files[0]);
    // A file added to an internal task is internal too
    save(async () => { await api.post(`/files/${task.id}?is_internal=${task.is_internal}`, form); files.reload(); input.value = ''; }, 'Uploaded');
  };
  return (
    <section id="files">
      <h2>Files</h2>
      {files.data.length > 0
        ? <ul className="rows files">{files.data.map((f) => <FileRow key={f.id} file={f} onChange={files.reload} />)}</ul>
        : <p className="notice">No files on this task.</p>}
      {isDemo
        ? <p className="hint">Uploads are turned off in this demo, and the files listed are names only.</p>
        : <label className="upload">Add a file <input type="file" disabled={busy} onChange={upload} /> {note}</label>}
    </section>
  );
};

const Comments = ({ task, comments }) => {
  const { isClient } = useAuth();
  const { save, busy, note } = useSave();
  const [text, setText] = useState('');
  const [internal, setInternal] = useState(false);
  const submit = async (e) => {
    e.preventDefault();
    const saved = await save(async () => {
      await api.post('/comments/', { task_id: task.id, content: text.trim(), is_internal: internal || task.is_internal });
      comments.reload();
    }, 'Comment added');
    if (saved) setText('');
  };
  return (
    <section>
      <h2>Comments</h2>
      {comments.data.length > 0 ? (
        <ol className="comments">
          {comments.data.map((c) => (
            <li key={c.id}>
              <p className="meta"><strong>{c.user_name}</strong> <time>{dateTime(c.created_at)}</time>{c.is_internal && <span className="internal">Internal</span>}</p>
              <p className="text">{c.content}</p>
            </li>
          ))}
        </ol>
      ) : <p className="notice">No comments yet.</p>}
      <form className="comment-form" onSubmit={submit}>
        <label>Add a comment<textarea rows={3} maxLength={5000} required value={text} onChange={(e) => setText(e.target.value)} /></label>
        <div className="actions">
          <button type="submit" disabled={busy || !text.trim()}>Add comment</button>
          {!isClient && !task.is_internal && (
            <label className="check"><input type="checkbox" checked={internal} onChange={(e) => setInternal(e.target.checked)} /> Internal, the client will not see it</label>
          )}
          {note}
        </div>
      </form>
    </section>
  );
};

const Time = ({ task }) => {
  const entries = useApi(`/time/${task.id}`);
  const { save, busy, note } = useSave();
  const [form, setForm] = useState({ date: today(), hours: '', note: '' });
  const field = (name) => ({ value: form[name], onChange: (e) => setForm({ ...form, [name]: e.target.value }) });
  const submit = async (e) => {
    e.preventDefault();
    const saved = await save(async () => {
      await api.post('/time/', { task_id: task.id, date: form.date, duration_minutes: Math.round(form.hours * 60), note: form.note.trim() });
      entries.reload();
    }, 'Time added');
    if (saved) setForm({ ...form, hours: '', note: '' });
  };
  return (
    <section>
      <Loaded of={[entries]} what="logged time">
        {() => (
          <>
            <h2>Logged time <span className="n">{hours(entries.data.reduce((sum, t) => sum + t.duration_minutes, 0))}</span></h2>
            {entries.data.length > 0 ? (
              <ul className="rows time">
                {entries.data.map((t) => (
                  <li key={t.id}>
                    <span>{t.note || 'No note'}<span className="sub">{t.user_name}, {shortDate(t.date)}</span></span>
                    <span>{hours(t.duration_minutes)}</span>
                  </li>
                ))}
              </ul>
            ) : <p className="notice">No time logged yet.</p>}
            <form className="time-form" onSubmit={submit}>
              <label>Hours<input type="number" min="0.25" max="24" step="0.25" required {...field('hours')} /></label>
              <label>Date<input type="date" max={today()} required {...field('date')} /></label>
              <label className="wide">What was done<input type="text" maxLength={200} {...field('note')} /></label>
              <div className="actions wide"><button type="submit" className="plain" disabled={busy}>Add time</button>{note}</div>
            </form>
          </>
        )}
      </Loaded>
    </section>
  );
};

export const Task = () => {
  const { id } = useParams();
  const path = encodeURIComponent(id);
  const { isClient } = useAuth();
  const task = useApi(`/tasks/${path}`);
  const comments = useApi(`/comments/${path}`);
  const files = useApi(`/files/${path}`);
  return (
    <Page title={task.data?.title || 'Task'}>
      <Loaded of={[task, comments, files]} what="the task">
        {() => (
          <>
            <p className="crumb"><Link to="/tasks">Tasks</Link> / <Link to={`/projects/${task.data.project_id}`}>{task.data.project_name}</Link></p>
            <h1>{task.data.title}{task.data.is_internal && <span className="internal">Internal</span>}</h1>
            <div className="task">
              <div className="side"><Facts task={task.data} onChange={task.reload} /></div>
              <div className="body">
                <p className="text">{task.data.description || <span className="muted">No description.</span>}</p>
                <Files task={task.data} files={files} />
                <Comments task={task.data} comments={comments} />
              </div>
              {!isClient && <div className="side time-side"><Time task={task.data} /></div>}
            </div>
          </>
        )}
      </Loaded>
    </Page>
  );
};
