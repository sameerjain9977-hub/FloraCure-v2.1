import api from './api';

export const getHerbs = async ({
  page = 1,
  pageSize = 20,
  search = '',
  family = '',
  isModelSupported = null,
  verificationStatus = '',
} = {}) => {
  const params = { page, page_size: pageSize };
  if (search) params.search = search;
  if (family) params.family = family;
  if (isModelSupported !== null && isModelSupported !== undefined && isModelSupported !== '') {
    params.is_model_supported = isModelSupported;
  }
  if (verificationStatus) params.verification_status = verificationStatus;

  const response = await api.get('/herbs', { params });
  return response.data;
};

export const getHerbById = async (id) => {
  const response = await api.get(`/herbs/${id}`);
  return response.data;
};

export const getHerbFamilies = async () => {
  const response = await api.get('/herbs/families');
  return response.data;
};

export const searchHerbsFast = async (query, limit = 10) => {
  const response = await api.get('/herbs/search', { params: { q: query, limit } });
  return response.data;
};
