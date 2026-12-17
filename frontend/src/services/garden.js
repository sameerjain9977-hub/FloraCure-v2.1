import api from './api';

export const getGardenStats = async () => {
  const { data } = await api.get('/garden/stats');
  return data;
};

export const getGardenReminders = async () => {
  const { data } = await api.get('/garden/reminders');
  return data;
};

export const getGardenPlants = async ({ q = '', location = '', page = 1, pageSize = 50 } = {}) => {
  const params = { page, page_size: pageSize };
  if (q) params.q = q;
  if (location) params.location = location;
  const { data } = await api.get('/garden/plants', { params });
  return data;
};

export const addGardenPlant = async (plantData) => {
  const { data } = await api.post('/garden/plants', plantData);
  return data;
};

export const getGardenPlantById = async (id) => {
  const { data } = await api.get(`/garden/plants/${id}`);
  return data;
};

export const updateGardenPlant = async (id, updateData) => {
  const { data } = await api.patch(`/garden/plants/${id}`, updateData);
  return data;
};

export const deleteGardenPlant = async (id) => {
  await api.delete(`/garden/plants/${id}`);
};

export const uploadPlantPhoto = async (plantId, file) => {
  const formData = new FormData();
  formData.append('image', file);
  const { data } = await api.post(`/garden/plants/${plantId}/photo`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return data;
};

export const getPlantCareLogs = async (plantId) => {
  const { data } = await api.get(`/garden/plants/${plantId}/logs`);
  return data;
};

export const addPlantCareLog = async (plantId, logData) => {
  const { data } = await api.post(`/garden/plants/${plantId}/logs`, logData);
  return data;
};

export const deletePlantCareLog = async (logId) => {
  await api.delete(`/garden/logs/${logId}`);
};

export const getPlantSchedules = async (plantId) => {
  const { data } = await api.get(`/garden/plants/${plantId}/schedules`);
  return data;
};

export const addPlantSchedule = async (plantId, schedData) => {
  const { data } = await api.post(`/garden/plants/${plantId}/schedules`, schedData);
  return data;
};

export const updatePlantSchedule = async (schedId, schedData) => {
  const { data } = await api.patch(`/garden/schedules/${schedId}`, schedData);
  return data;
};

export const deletePlantSchedule = async (schedId) => {
  await api.delete(`/garden/schedules/${schedId}`);
};

export const completeScheduleTask = async (schedId, notes = '', logActivity = true) => {
  const { data } = await api.post(`/garden/schedules/${schedId}/complete`, {
    notes,
    log_activity: logActivity,
  });
  return data;
};
