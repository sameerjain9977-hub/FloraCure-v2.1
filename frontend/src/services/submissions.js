import api from './api';

export const submitHerbSpecimen = async (formData) => {
  const response = await api.post('/submissions', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  });
  return response.data;
};

export const getMySubmissions = async () => {
  const response = await api.get('/submissions/my');
  return response.data;
};

export const getSubmissionById = async (id) => {
  const response = await api.get(`/submissions/${id}`);
  return response.data;
};

export const getAdminSubmissions = async (status = null) => {
  const params = status ? { status } : {};
  const response = await api.get('/submissions/admin', { params });
  return response.data;
};

export const reviewSubmission = async (id, { status, adminFeedback }) => {
  const response = await api.patch(`/submissions/admin/${id}/review`, {
    status,
    admin_feedback: adminFeedback,
  });
  return response.data;
};
