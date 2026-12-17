import api from './api';

export const identifyPlantImage = async (imageFile) => {
  const formData = new FormData();
  formData.append('image', imageFile);

  const response = await api.post('/identification', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
    timeout: 30000,
  });
  return response.data;
};

export const getScanHistory = async ({ page = 1, pageSize = 20 } = {}) => {
  const response = await api.get('/identification/history', {
    params: { page, page_size: pageSize },
  });
  return response.data;
};

export const getScanDetail = async (scanId) => {
  const response = await api.get(`/identification/history/${scanId}`);
  return response.data;
};

export const deleteScanRecord = async (scanId) => {
  const response = await api.delete(`/identification/history/${scanId}`);
  return response.data;
};
