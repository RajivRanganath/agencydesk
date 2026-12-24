import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react';
import api, { reason } from '../services/api';
import { STATUS } from '../services/format';
import { useAuth } from './AuthContext';

const WorkspaceContext = createContext();

/** Projects, tasks, files and people of the current agency, and everything that changes them. */
export const useWorkspace = () => useContext(WorkspaceContext);

export const WorkspaceProvider = ({ children }) => {
  const { isClient } = useAuth();
  const [data, setData] = useState(null);
  const [failed, setFailed] = useState(false);
  const [toast, setToast] = useState(null);
  const latest = useRef(0);

  const load = useCallback(async () => {
    latest.current += 1;
    const mine = latest.current;
    try {
      const [projects, tasks, files, team] = await Promise.all([
        api.get('/projects/'),
        api.get('/tasks/'),
        api.get('/files/'),
        isClient ? { data: [] } : api.get('/team/'),
      ]);
      // Only the newest answer counts
      if (mine !== latest.current) return;
      setData({ projects: projects.data, tasks: tasks.data, files: files.data, team: team.data });
      setFailed(false);
    } catch {
      if (mine === latest.current) setFailed(true);
    }
  }, [isClient]);

  useEffect(() => { load(); }, [load]);

  const tell = useCallback((message, undo) => setToast({ message, undo, key: Date.now() }), []);

  /** Run a change, then reload. Returns the result of the action, or undefined when it failed. */
  const run = useCallback(async (action) => {
    try {
      return (await action()) ?? true;
    } catch (error) {
      tell(`${reason(error)}.`);
      return undefined;
    } finally {
      await load();
    }
  }, [load, tell]);

  const actions = useMemo(() => {
    // assignee_name is only for showing the change at once, the server works it out from the id
    const patch = (id, { assignee_name: _, ...changes }) => api.patch(`/tasks/${id}`, changes);

    const changeTask = async (task, changes) => {
      const before = Object.fromEntries(Object.keys(changes).map((key) => [key, task[key]]));
      // Show it at once. The reload after saving puts back the truth if it was refused.
      setData((old) => ({ ...old, tasks: old.tasks.map((t) => (t.id === task.id ? { ...t, ...changes } : t)) }));
      const saved = await run(() => patch(task.id, changes));
      if (!saved) return;
      const message = changes.status ? `Moved to ${STATUS[changes.status]}`
        : 'due_date' in changes ? 'Due date changed' : saved.data.assignee_name ? `Given to ${saved.data.assignee_name}` : 'Nobody is on this task now';
      tell(message, () => run(() => patch(task.id, before)));
    };

    /** status: approved, or needs_changes with a comment that says why. */
    const decide = async (file, task, status, comment) => {
      const set = (to) => api.put(`/files/${file.id}/status`, { status: to });
      const saved = await run(async () => {
        if (comment) await api.post('/comments/', { task_id: file.task_id, content: comment });
        return set(status);
      });
      if (!saved) return false;
      const undo = comment ? undefined : () => run(async () => {
        await set(file.status);
        // Taking a decision back moves the task to client review. Staff may have had it somewhere else.
        if (!isClient && task.status !== 'client_review') await patch(task.id, { status: task.status });
      });
      tell(status === 'approved' ? 'Approved' : 'Sent back with your comment', undo);
      return true;
    };

    const addTask = async (body) => {
      const saved = await run(() => api.post('/tasks/', body));
      if (saved) tell('Task added');
      return saved?.data;
    };

    return { changeTask, decide, addTask };
  }, [isClient, run, tell]);

  const value = {
    ...data,
    ...actions,
    ready: !!data,
    failed: failed && !data,
    reload: load,
    run,
    toast,
    clearToast: useCallback(() => setToast(null), []),
  };
  return <WorkspaceContext.Provider value={value}>{children}</WorkspaceContext.Provider>;
};
