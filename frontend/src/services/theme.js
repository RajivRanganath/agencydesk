import { useState } from 'react';

const root = document.documentElement;

export const applyTheme = () => root.classList.toggle('dark', localStorage.getItem('theme') === 'dark');

export const useDark = () => {
  const [dark, setDark] = useState(root.classList.contains('dark'));
  const toggle = () => {
    localStorage.setItem('theme', dark ? 'light' : 'dark');
    applyTheme();
    setDark(!dark);
  };
  return [dark, toggle];
};
