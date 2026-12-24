import { useEffect, useRef, useState } from 'react';
import { useWorkspace } from '../contexts/WorkspaceContext';
import { initials, personColor, projectColor } from '../services/colors';
import { dueText, isLate } from '../services/format';

export const Avatar = ({ name }) => (name
  ? <span className="avatar" style={{ background: personColor(name) }} title={name}><span aria-hidden="true">{initials(name)}</span><span className="sr-only">{name}</span></span>
  : <span className="avatar nobody" title="Nobody yet"><span className="sr-only">Nobody yet</span></span>);

export const Dot = ({ project, onSidebar }) => <i className="dot" style={{ background: projectColor(project, onSidebar) }} />;

export const ProjectName = ({ id }) => {
  const project = useWorkspace().projects.find((p) => p.id === id);
  return <span className="project"><Dot project={project} /><span className="cut">{project?.name}</span></span>;
};

export const Due = ({ task }) => <span className={isLate(task) ? 'due late' : 'due'}>{dueText(task)}</span>;

/** A button that opens a small list of choices. children gets a function that closes it. */
export const Menu = ({ button, label, className, up, disabled, children }) => {
  const [open, setOpen] = useState(false);
  const box = useRef(null);
  const trigger = useRef(null);

  useEffect(() => {
    if (!open) return undefined;
    box.current.querySelector('.menu button, .menu input')?.focus();
    const outside = (e) => { if (!box.current.contains(e.target)) setOpen(false); };
    document.addEventListener('pointerdown', outside);
    return () => document.removeEventListener('pointerdown', outside);
  }, [open]);

  const close = () => { setOpen(false); trigger.current.focus(); };

  const onKeyDown = (e) => {
    if (!open) return;
    if (e.key === 'Escape') { e.stopPropagation(); close(); }
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      const items = [...box.current.querySelectorAll('.menu button')];
      const next = items[items.indexOf(document.activeElement) + (e.key === 'ArrowDown' ? 1 : -1)];
      if (next) { e.preventDefault(); next.focus(); }
    }
  };

  return (
    <span className="menu-box" ref={box} onKeyDown={onKeyDown}
      onBlur={(e) => { if (e.relatedTarget && !box.current.contains(e.relatedTarget)) setOpen(false); }}>
      <button type="button" className={className} ref={trigger} disabled={disabled} aria-label={label} aria-expanded={open}
        onClick={() => setOpen(!open)}>{button}</button>
      {open && <div className={up ? 'menu up' : 'menu'}>{children(close)}</div>}
    </span>
  );
};
