export const STATUS = { todo: 'To do', in_progress: 'In progress', done: 'Done' };
export const FILE_STATUS = { pending: 'Waiting for approval', approved: 'Approved', needs_changes: 'Needs changes' };
export const ROLE = { agency_admin: 'Admin', agency_member: 'Member', client_user: 'Client' };

const DAY = 24 * 60 * 60 * 1000;

const pad = (n) => String(n).padStart(2, '0');

/** Today as YYYY-MM-DD in the visitor's own time zone. */
export const today = () => {
  const d = new Date();
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
};

/** Whole days from today to a YYYY-MM-DD date. Below zero is in the past. */
export const daysUntil = (date) => Math.round((Date.parse(date) - Date.parse(today())) / DAY);

export const isLate = (task) => task.status !== 'done' && !!task.due_date && daysUntil(task.due_date) < 0;

export const isDueSoon = (task) => {
  if (task.status === 'done' || !task.due_date) return false;
  const days = daysUntil(task.due_date);
  return days >= 0 && days <= 7;
};

/** 22 Dec, with the year only when it is not this year. */
export const shortDate = (date) => {
  const d = new Date(`${date}T00:00:00`);
  const year = d.getFullYear() === new Date().getFullYear() ? undefined : 'numeric';
  return d.toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year });
};

/** Comment times come from the server in UTC without a zone. */
export const dateTime = (value) => new Date(`${value}Z`).toLocaleString('en-GB', {
  day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit',
});

export const count = (n, word) => `${n} ${word}${n === 1 ? '' : 's'}`;

export const lateText = (date) => `${count(-daysUntil(date), 'day')} late`;

export const hours = (minutes) => {
  const h = Math.floor(minutes / 60);
  const m = minutes % 60;
  return [h && `${h}h`, m && `${m}m`].filter(Boolean).join(' ') || '0h';
};
