/** Project colors by the name stored on the project: [on light backgrounds, on the green sidebar]. */
const PROJECT = {
  green: ['#2f9e6e', '#6fd8a6'],
  pink: ['#c2487a', '#f391b9'],
  blue: ['#3b7ddd', '#8fbcff'],
  orange: ['#d9822b', '#ffb56b'],
  purple: ['#8a5fc7', '#c8adf2'],
  teal: ['#1c8a94', '#74d2d9'],
};
const PEOPLE = ['#2b6cb0', '#b4532a', '#4a7c59', '#8a5a83', '#5b6472', '#7a6a2f', '#a33f5b'];

/** The same text always gives the same item. */
const pick = (list, text = '') => list[[...text].reduce((sum, c) => (sum * 27 + c.charCodeAt(0)) % 9973, 66) % list.length];

export const projectColor = (project, onSidebar = false) =>
  (PROJECT[project?.color] || pick(Object.values(PROJECT), project?.name))[onSidebar ? 1 : 0];

export const personColor = (name) => pick(PEOPLE, name);

export const initials = (name) => name.split(' ').map((word) => word[0]).slice(0, 2).join('').toUpperCase();
