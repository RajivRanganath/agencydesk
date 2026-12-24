import { useEffect } from 'react';
import { useWorkspace } from '../contexts/WorkspaceContext';

export const Toast = () => {
  const { toast, clearToast } = useWorkspace();
  useEffect(() => {
    if (!toast) return undefined;
    const timer = setTimeout(clearToast, 6000);
    return () => clearTimeout(timer);
  }, [toast, clearToast]);
  return (
    <div role="status" className="toast-area">
      {toast && (
        <div className="toast" key={toast.key}>
          {toast.message}
          {toast.undo && <button type="button" onClick={() => { clearToast(); toast.undo(); }}>Undo</button>}
        </div>
      )}
    </div>
  );
};
