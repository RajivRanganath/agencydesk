import { Loaded, Page } from '../components/Page';
import { TaskList } from '../components/TaskList';
import useApi from '../services/useApi';

export const Tasks = () => {
  const tasks = useApi('/tasks/');
  return (
    <Page title="Tasks">
      <h1>Tasks</h1>
      <Loaded of={[tasks]} what="tasks">{() => <TaskList tasks={tasks.data} />}</Loaded>
    </Page>
  );
};
