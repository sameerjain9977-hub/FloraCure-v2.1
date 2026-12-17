import api from './api';

export const getGuidanceTopics = async () => {
  const { data } = await api.get('/guidance/topics');
  return data;
};

export const searchGuidance = async (query) => {
  const { data } = await api.get('/guidance/search', { params: { q: query } });
  return data;
};
