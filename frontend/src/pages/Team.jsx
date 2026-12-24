import { Loaded, Page } from '../components/Page';
import { ROLE } from '../services/format';
import useApi from '../services/useApi';

const People = ({ title, people, second, value }) => (
  <section>
    <h2>{title} <span className="n">{people.length}</span></h2>
    <table className="people">
      <thead>
        <tr><th scope="col">Name</th><th scope="col">{second}</th><th scope="col">Projects</th><th scope="col">Email</th></tr>
      </thead>
      <tbody>
        {people.map((p) => (
          <tr key={p.user_id}>
            <td>{p.full_name}</td>
            <td>{value(p)}</td>
            <td>{p.role === 'agency_admin' ? 'All' : p.projects.join(', ') || <span className="muted">None</span>}</td>
            <td>{p.email}</td>
          </tr>
        ))}
      </tbody>
    </table>
  </section>
);

export const Team = () => {
  const team = useApi('/team/');
  return (
    <Page title="Team">
      <h1>Team</h1>
      <Loaded of={[team]} what="the team">
        {() => {
          const clients = team.data.filter((p) => p.role === 'client_user');
          return (
            <>
              <People title="Staff" second="Role" value={(p) => ROLE[p.role]} people={team.data.filter((p) => p.role !== 'client_user')} />
              {clients.length > 0 && <People title="Client contacts" second="Client" value={(p) => p.client_name} people={clients} />}
            </>
          );
        }}
      </Loaded>
    </Page>
  );
};
