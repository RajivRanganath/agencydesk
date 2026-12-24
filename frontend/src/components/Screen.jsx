import { useEffect } from 'react';

/** The frame of every page: heading, tools on the right, content, and the open task beside it. */
export const Screen = ({ title, sub, tools, pane, children }) => {
  useEffect(() => { document.title = `${title} | AgencyDesk`; }, [title]);
  return (
    <main id="main" className={pane ? 'screen with-pane' : 'screen'} tabIndex={-1}>
      <section className="work">
        <header>
          <div><h1>{title}</h1>{sub && <p className="sub">{sub}</p>}</div>
          {tools}
        </header>
        {children}
      </section>
      {pane}
    </main>
  );
};
