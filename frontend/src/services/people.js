/** Staff who can see a project: admins, and the members who are on it. */
export const staffFor = (team, projectId) =>
  team.filter((p) => p.role === 'agency_admin' || (p.role === 'agency_member' && p.project_ids.includes(projectId)));
