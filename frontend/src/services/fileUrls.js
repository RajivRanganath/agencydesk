import api from './api';

const IMAGE = /\.(png|jpe?g|webp|gif)$/i;
const urls = new Map();

export const isImage = (file) => IMAGE.test(file.filename);

/** Files need the sign-in header, so they are fetched here and shown from memory. Each is loaded once. */
export const fileUrl = (file) => {
  if (!urls.has(file.id)) {
    const loading = api.get(`/files/${file.id}/download`, { responseType: 'blob' }).then((res) => URL.createObjectURL(res.data));
    loading.catch(() => urls.delete(file.id));
    urls.set(file.id, loading);
  }
  return urls.get(file.id);
};

export const saveFile = async (file) => {
  const link = document.createElement('a');
  link.href = await fileUrl(file);
  link.download = file.filename;
  link.click();
};
