import { useEffect } from 'react';

export const Page = ({ title, children }) => {
  useEffect(() => { document.title = `${title} | AgencyDesk`; }, [title]);
  return children;
};

/** Shows the loading or error state of useApi results, and the children once all of them have data. */
export const Loaded = ({ of, what, children }) => {
  const failed = of.find((r) => r.error);
  if (failed) {
    const status = failed.error.response?.status;
    if (status === 403 || status === 404) {
      return <p className="notice">This page does not exist in the current agency, or you do not have access to it.</p>;
    }
    return (
      <p className="notice" role="alert">
        Could not load {what}. <button type="button" className="link" onClick={() => of.forEach((r) => r.reload())}>Try again</button>
      </p>
    );
  }
  if (of.some((r) => r.data === undefined)) return <p className="notice" role="status">Loading {what}</p>;
  return children();
};
