# AgencyDesk frontend

React and Vite, with plain CSS in `src/index.css` and no component library.

- `src/contexts/AuthContext.jsx`: who is signed in, and in which agency.
- `src/contexts/WorkspaceContext.jsx`: projects, tasks, files and people of that agency, and every change to them, with undo.
- `src/pages`: one file per page. The open task, the view and the person filter live in the address.
- `src/components/TaskPane.jsx`: the panel with one task.

```bash
npm install
npm run dev    # passes /api on to http://localhost:8000
npm run lint
npm run build
```
