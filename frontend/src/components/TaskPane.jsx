import { useEffect, useRef, useState } from 'react';
import { useAuth } from '../contexts/AuthContext';
import { useWorkspace } from '../contexts/WorkspaceContext';
import api, { reason } from '../services/api';
import { saveFile } from '../services/fileUrls';
import { fullTime, hours, isLate, lateText, shortDate, STATUS, today, when } from '../services/format';
import { staffFor } from '../services/people';
import useApi from '../services/useApi';
import { Avatar, Menu, ProjectName } from './bits';
import { FilePreview } from './FilePreview';
import { Close, Lock, StatusIcon } from './icons';

const TeamOnly = () => <span className="team-only"><Lock />Team only</span>;

const FACE = { approved: 'Approved', needs_changes: 'Changes asked' };

export const Decision = ({ file, onAsk }) => {
  const { tasks, decide } = useWorkspace();
  const [busy, setBusy] = useState(false);
  if (file.status !== 'pending') return <span className={`tag ${file.status}`}>{FACE[file.status]}</span>;
  const approve = async () => {
    setBusy(true);
    await decide(file, tasks.find((t) => t.id === file.task_id), 'approved');
    setBusy(false);
  };
  return (
    <div className="decision">
      <button type="button" className="approve" disabled={busy} onClick={approve} aria-label={`Approve ${file.filename}`}>Approve</button>
      <button type="button" className="plain" disabled={busy} onClick={() => onAsk(file.id)} aria-label={`Ask for changes to ${file.filename}`}>Ask for changes</button>
    </div>
  );
};

const FileBlock = ({ file, onAsk }) => (
  <div className="file">
    <FilePreview file={file} />
    <p>
      <b className="cut">{file.filename}</b>
      {file.is_internal ? <TeamOnly /> : file.status !== 'pending' && <Decision file={file} />}
      <button type="button" className="text" onClick={() => saveFile(file)} aria-label={`Download ${file.filename}`}>Download</button>
    </p>
    {!file.is_internal && file.status === 'pending' && <Decision file={file} onAsk={onAsk} />}
  </div>
);

const Upload = ({ task }) => {
  const { run } = useWorkspace();
  const upload = async (e) => {
    const input = e.target;
    if (!input.files[0]) return;
    const form = new FormData();
    form.append('file', input.files[0]);
    // A file added to an internal task is internal too
    await run(() => api.post(`/files/${task.id}?is_internal=${task.is_internal}`, form));
    input.value = '';
  };
  return <label className="upload">Add a file<input type="file" onChange={upload} /></label>;
};

const DuePicker = ({ task }) => {
  const { changeTask } = useWorkspace();
  const input = useRef(null);
  const text = !task.due_date ? 'No date' : `${shortDate(task.due_date)}${isLate(task) ? `, ${lateText(task.due_date)}` : ''}`;
  return (
    <span className="menu-box">
      <button type="button" className={isLate(task) ? 'pick late' : 'pick'} onClick={() => input.current.showPicker()}>{text}</button>
      <input ref={input} type="date" className="hidden-date" tabIndex={-1} aria-hidden="true" value={task.due_date || ''}
        onChange={(e) => changeTask(task, { due_date: e.target.value || null })} />
    </span>
  );
};

const TimeSpent = ({ task }) => {
  const time = useApi(`/time/${task.id}`);
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({ hours: '', note: '' });
  const [error, setError] = useState('');
  if (!time.data) return <dd>{time.error ? 'Could not load' : ''}</dd>;

  const add = async (e) => {
    e.preventDefault();
    try {
      await api.post('/time/', { task_id: task.id, date: today(), duration_minutes: Math.round(form.hours * 60), note: form.note.trim() });
      setForm({ hours: '', note: '' });
      setError('');
      time.reload();
    } catch (err) {
      setError(`${reason(err)}.`);
    }
  };

  return (
    <dd className="time">
      <button type="button" className="pick" aria-expanded={open} onClick={() => setOpen(!open)}>{hours(time.data.reduce((sum, t) => sum + t.duration_minutes, 0))}</button>
      {open && (
        <div className="time-list">
          {time.data.map((t) => (
            <p key={t.id}><span>{t.note || 'No note'}<small>{t.user_name}, {shortDate(t.date)}</small></span><b>{hours(t.duration_minutes)}</b></p>
          ))}
          <form onSubmit={add}>
            <input type="number" min="0.25" max="24" step="0.25" required placeholder="Hours" aria-label="Hours" value={form.hours} onChange={(e) => setForm({ ...form, hours: e.target.value })} />
            <input type="text" maxLength={200} placeholder="What you did" aria-label="What you did" value={form.note} onChange={(e) => setForm({ ...form, note: e.target.value })} />
            <button type="submit" className="plain">Add</button>
          </form>
          {error && <p className="late" role="alert">{error}</p>}
        </div>
      )}
    </dd>
  );
};

const Facts = ({ task }) => {
  const { isClient } = useAuth();
  const { team, changeTask } = useWorkspace();
  const status = <><StatusIcon status={task.status} />{STATUS[task.status]}</>;
  const person = <><Avatar name={task.assignee_name} />{task.assignee_name || 'Nobody yet'}</>;
  if (isClient) {
    return (
      <dl>
        <dt>Status</dt><dd><span className="pick">{status}</span></dd>
        <dt>Assignee</dt><dd><span className="pick">{person}</span></dd>
        <dt>Due</dt><dd className={isLate(task) ? 'late' : undefined}><span className="pick">{task.due_date ? shortDate(task.due_date) : 'No date'}{isLate(task) && `, ${lateText(task.due_date)}`}</span></dd>
      </dl>
    );
  }
  const statuses = Object.keys(STATUS).filter((s) => s !== 'client_review' || !task.is_internal);
  const people = [...staffFor(team, task.project_id), { user_id: null, full_name: null }];
  return (
    <dl>
      <dt>Status</dt>
      <dd>
        <Menu className="pick" button={status}>
          {(close) => statuses.map((s) => (
            <button type="button" key={s} onClick={() => { close(); if (s !== task.status) changeTask(task, { status: s }); }}><StatusIcon status={s} />{STATUS[s]}</button>
          ))}
        </Menu>
      </dd>
      <dt>Assignee</dt>
      <dd>
        <Menu className="pick" button={person}>
          {(close) => people.map((p) => (
            <button type="button" key={p.user_id} onClick={() => { close(); if (p.user_id !== task.assignee_id) changeTask(task, { assignee_id: p.user_id, assignee_name: p.full_name }); }}>
              <Avatar name={p.full_name} />{p.full_name || 'Nobody yet'}
            </button>
          ))}
        </Menu>
      </dd>
      <dt>Due</dt><dd><DuePicker task={task} /></dd>
      <dt>Time spent</dt><TimeSpent task={task} />
    </dl>
  );
};

/** Comment box. While a file is being sent back, the comment says what should change. */
const Say = ({ task, asking, onAsked, onSent }) => {
  const { agency, isClient } = useAuth();
  const { projects, files, decide, run } = useWorkspace();
  const [text, setText] = useState('');
  const [teamOnly, setTeamOnly] = useState(false);
  const [busy, setBusy] = useState(false);
  const box = useRef(null);
  const file = files.find((f) => f.id === asking);
  const internal = task.is_internal || (teamOnly && !file);
  const client = projects.find((p) => p.id === task.project_id)?.client_name;

  useEffect(() => { if (asking) box.current.focus(); }, [asking]);
  useEffect(() => {
    box.current.style.height = '0';
    box.current.style.height = `${Math.min(box.current.scrollHeight, 132)}px`;
  }, [text]);

  const send = async (e) => {
    e.preventDefault();
    const content = text.trim();
    if (!content || busy) return;
    setBusy(true);
    const saved = file
      ? await decide(file, task, 'needs_changes', content)
      : await run(() => api.post('/comments/', { task_id: task.id, content, is_internal: internal }));
    setBusy(false);
    if (!saved) return;
    setText('');
    onAsked(null);
    onSent();
  };

  let who = `${client} will see this`;
  if (internal) who = 'Only your team will see this';
  else if (isClient) who = `${agency.agency_name} will see this`;

  return (
    <form className="say" onSubmit={send}>
      <div className="box">
        <textarea ref={box} rows={1} maxLength={5000} value={text} aria-label={file ? 'What should change' : 'Comment'}
          placeholder={file ? 'What should change?' : internal ? 'Write a note for the team' : 'Write a comment'}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => { if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) send(e); }} />
        <button type="submit" className="primary" disabled={busy || !text.trim()}>Send</button>
      </div>
      <p>
        <span>{internal && <Lock />}{file ? `Sends ${file.filename} back` : who}</span>
        {file && <button type="button" className="text" onClick={() => onAsked(null)}>Cancel</button>}
        {!file && !isClient && !task.is_internal && (
          <label className="check"><input type="checkbox" checked={teamOnly} onChange={(e) => setTeamOnly(e.target.checked)} />Team only</label>
        )}
      </p>
    </form>
  );
};

/** One task: facts, files and comments. asking is the id of a file that is being sent back. */
export const TaskPane = ({ id, asking, onAsk, onClose }) => {
  const { isDemo } = useAuth();
  const { tasks, files } = useWorkspace();
  const comments = useApi(`/comments/${encodeURIComponent(id)}`);
  const scroller = useRef(null);
  const sent = useRef(false);
  const task = tasks.find((t) => t.id === id);

  // Show the newest comment after sending one
  useEffect(() => {
    if (sent.current && comments.data) {
      sent.current = false;
      scroller.current.scrollTop = scroller.current.scrollHeight;
    }
  }, [comments.data]);

  const close = <button type="button" className="icon close" onClick={onClose} aria-label="Close task"><Close /></button>;
  if (!task) {
    return (
      <aside className="pane" aria-label="Task">
        <div className="scroll"><div className="top">{close}</div><p className="empty">This task does not exist here, or you do not have access to it.</p></div>
      </aside>
    );
  }
  return (
    <aside className="pane" aria-label="Task">
      <div className="scroll" ref={scroller}>
        <div className="top"><ProjectName id={task.project_id} />{task.is_internal && <TeamOnly />}{close}</div>
        <h2>{task.title}</h2>
        {task.description && <p className="about">{task.description}</p>}
        <Facts task={task} />
        {files.filter((f) => f.task_id === id).sort((a, b) => a.is_internal - b.is_internal)
          .map((f) => <FileBlock key={f.id} file={f} onAsk={onAsk} />)}
        {!isDemo && <Upload task={task} />}
        {comments.error && <p className="empty">Could not load the comments. <button type="button" className="text" onClick={comments.reload}>Try again</button></p>}
        <ol className="comments">
          {comments.data?.map((c) => (
            <li key={c.id}>
              <Avatar name={c.user_name} />
              <div>
                <p><b>{c.user_name}</b><time title={fullTime(c.created_at)}>{when(c.created_at)}</time>{c.is_internal && !task.is_internal && <TeamOnly />}</p>
                <p className="words">{c.content}</p>
              </div>
            </li>
          ))}
        </ol>
      </div>
      <Say task={task} asking={asking} onAsked={onAsk} onSent={() => { sent.current = true; comments.reload(); }} />
    </aside>
  );
};
