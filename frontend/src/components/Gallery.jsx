import { ProjectName } from './bits';
import { Thumb } from './FilePreview';
import { Decision } from './TaskPane';

/** Files as large pictures, with the buttons to decide on them. */
export const Gallery = ({ files, onOpen, onAsk }) => (
  <div className="gallery">
    {files.map((f) => (
      <article key={f.id}>
        <button type="button" className="preview" onClick={() => onOpen(f.task_id)}><Thumb file={f} /><span className="name">{f.task_title}</span></button>
        <ProjectName id={f.project_id} />
        <Decision file={f} onAsk={(file) => onAsk(file, f.task_id)} />
      </article>
    ))}
  </div>
);
