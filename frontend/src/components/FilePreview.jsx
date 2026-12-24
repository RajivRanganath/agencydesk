import { useEffect, useRef, useState } from 'react';
import { fileUrl, isImage, saveFile } from '../services/fileUrls';

const useFileUrl = (file) => {
  const [url, setUrl] = useState();
  useEffect(() => {
    let current = true;
    if (isImage(file)) fileUrl(file).then((u) => current && setUrl(u)).catch(() => {});
    return () => { current = false; };
  }, [file]);
  return url;
};

/** The picture itself, or the file type when there is nothing to show. */
export const Thumb = ({ file }) => {
  const url = useFileUrl(file);
  return (
    <span className="art">
      {url && <img src={url} alt="" draggable="false" />}
      {!isImage(file) && <span className="kind">{file.filename.split('.').pop().toUpperCase()}</span>}
    </span>
  );
};

/** A preview that opens large when clicked. */
export const FilePreview = ({ file }) => {
  const url = useFileUrl(file);
  const dialog = useRef(null);
  if (!isImage(file)) return <Thumb file={file} />;
  return (
    <>
      <button type="button" className="preview" onClick={() => dialog.current.showModal()} aria-label={`Open ${file.filename}`}><Thumb file={file} /></button>
      <dialog ref={dialog} className="large" aria-label={file.filename} onClick={() => dialog.current.close()} onKeyDown={(e) => e.stopPropagation()}>
        {url && <img src={url} alt={file.filename} />}
        <p><b>{file.filename}</b>
          <button type="button" onClick={(e) => { e.stopPropagation(); saveFile(file); }}>Download</button>
          <button type="button">Close</button>
        </p>
      </dialog>
    </>
  );
};
