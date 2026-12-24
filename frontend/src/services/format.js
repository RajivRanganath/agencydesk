export const STATUS = { todo: 'To do', in_progress: 'In progress', client_review: 'Client review', done: 'Done' };
export const ROLE = { agency_admin: 'Admin', agency_member: 'Member', client_user: 'Client' };

const DAY = 24 * 60 * 60 * 1000;

const pad = (n) => String(n).padStart(2, '0');

const isoDate = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;

/** Today as YYYY-MM-DD in the visitor's own time zone, or a number of days from today. */
export const today = (plus = 0) => {
  const d = new Date();
  d.setDate(d.getDate() + plus);
  return isoDate(d);
};

/** Whole days from today to a YYYY-MM-DD date. Below zero is in the past. */
export const daysUntil = (date) => Math.round((Date.parse(date) - Date.parse(today())) / DAY);

export const isOpen = (task) => task.status !== 'done';

export const isLate = (task) => isOpen(task) && !!task.due_date && daysUntil(task.due_date) < 0;

export const isDueSoon = (task) => {
  if (!isOpen(task) || !task.due_date) return false;
  const days = daysUntil(task.due_date);
  return days >= 0 && days < 7;
};

/** Earliest first, tasks without a date last. */
export const byDue = (a, b) => (a.due_date || '9999').localeCompare(b.due_date || '9999');

export const count = (n, word) => `${n} ${word}${n === 1 ? '' : 's'}`;

/** 22 Dec, with the year only when it is not this year or the next few months. */
export const shortDate = (date) => {
  const d = new Date(`${date}T00:00:00`);
  const far = Math.abs(daysUntil(date)) > 180;
  return d.toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: far ? 'numeric' : undefined });
};

export const lateText = (date) => `${count(-daysUntil(date), 'day')} late`;

/** What a list shows in the due column. */
export const dueText = (task) => {
  if (!task.due_date) return 'No date';
  if (isLate(task)) return lateText(task.due_date);
  const days = daysUntil(task.due_date);
  if (isOpen(task) && days === 0) return 'Today';
  if (isOpen(task) && days === 1) return 'Tomorrow';
  return shortDate(task.due_date);
};

/** "4 late, 6 due in the next 7 days" */
export const dueSummary = (tasks) => {
  const late = tasks.filter(isLate).length;
  const soon = tasks.filter(isDueSoon).length;
  return [late > 0 && `${late} late`, soon > 0 && `${soon} due in the next 7 days`].filter(Boolean).join(', ') || 'Nothing due this week';
};

/** Comment times come from the server in UTC without a zone. */
const serverTime = (value) => new Date(`${value}Z`);

export const when = (value) => {
  const d = serverTime(value);
  if (Date.now() - d < 60 * 1000) return 'Now';
  const days = -daysUntil(isoDate(d));
  if (days <= 0) return d.toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' });
  if (days < 7) return d.toLocaleDateString('en-GB', { weekday: 'short' });
  return shortDate(isoDate(d));
};

export const fullTime = (value) => serverTime(value).toLocaleString('en-GB', { dateStyle: 'full', timeStyle: 'short' });

export const hours = (minutes) => {
  const h = Math.floor(minutes / 60);
  const m = minutes % 60;
  return [h && `${h}h`, m && `${pad(m)}m`].filter(Boolean).join(' ') || '0h';
};
