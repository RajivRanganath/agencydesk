import { Avatar, Dot } from '../components/bits';
import { Screen } from '../components/Screen';
import { useAuth } from '../contexts/AuthContext';
import { useWorkspace } from '../contexts/WorkspaceContext';
import { count, isLate, isOpen, ROLE } from '../services/format';

const Person = ({ person }) => {
  const { projects, tasks } = useWorkspace();
  const { isDemo } = useAuth();
  const isClient = person.role === 'client_user';
  const open = tasks.filter((t) => isOpen(t) && t.assignee_id === person.user_id);
  const late = open.filter(isLate).length;
  return (
    <li>
      <Avatar name={person.full_name} />
      <span className="who"><b className="cut">{person.full_name}</b><span className="cut">{isClient ? person.client_name : ROLE[person.role]}{!isDemo && `, ${person.email}`}</span></span>
      <span className="on">
        {person.role === 'agency_admin' ? 'All projects' : projects.filter((p) => person.project_ids.includes(p.id))
          .map((p) => <span className="project" key={p.id}><Dot project={p} />{p.name}</span>)}
      </span>
      {!isClient && <span className="load">{count(open.length, 'open task')}{late > 0 && <>, <span className="late">{late} late</span></>}</span>}
    </li>
  );
};

const Group = ({ title, people }) => (people.length === 0 ? null : (
  <section className="group">
    <h2>{title} <i>{people.length}</i></h2>
    <ul className="team">{people.map((p) => <Person key={p.user_id} person={p} />)}</ul>
  </section>
));

export const Team = () => {
  const { team } = useWorkspace();
  const staff = team.filter((p) => p.role !== 'client_user');
  const clients = team.filter((p) => p.role === 'client_user');
  return (
    <Screen title="Team" sub={`${staff.length} in the studio, ${count(clients.length, 'client contact')}`}>
      <div className="content"><Group title="Studio" people={staff} /><Group title="Clients" people={clients} /></div>
    </Screen>
  );
};
