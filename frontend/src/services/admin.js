import api from './api';

export const getAdminStats = async () => {
  const { data } = await api.get('/admin/stats');
  return data;
};

export const getAdminUsers = async ({ q = '', role = '', isActive = null, page = 1, pageSize = 20 } = {}) => {
  const params = { page, page_size: pageSize };
  if (q) params.q = q;
  if (role) params.role = role;
  if (isActive !== null && isActive !== '') params.is_active = isActive;
  const { data } = await api.get('/admin/users', { params });
  return data;
};

export const updateUserStatus = async (userId, isActive) => {
  const { data } = await api.patch(`/admin/users/${userId}/status`, { is_active: isActive });
  return data;
};

export const getAdminSubmissions = async (statusFilter = '') => {
  const params = {};
  if (statusFilter) params.status_filter = statusFilter;
  const { data } = await api.get('/admin/submissions', { params });
  return data;
};

export const updateHerbMetadata = async (herbId, metadata) => {
  const { data } = await api.patch(`/admin/herbs/${herbId}`, metadata);
  return data;
};

export const getAdminSystemStatus = async () => {
  const { data } = await api.get('/admin/system-status');
  return data;
};

export const getAdminActivity = async (limit = 20) => {
  const { data } = await api.get('/admin/activity', { params: { limit } });
  return data;
};
