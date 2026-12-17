import api from './api';

export const getChatStatus = async () => {
  const response = await api.get('/chat/status');
  return response.data;
};

export const getChatSessions = async () => {
  const response = await api.get('/chat/sessions');
  return response.data;
};

export const createChatSession = async (title = 'New Botanical Consultation', preferredProvider = null) => {
  const payload = { title };
  if (preferredProvider) payload.preferred_provider = preferredProvider;
  const response = await api.post('/chat/sessions', payload);
  return response.data;
};

export const getChatSessionById = async (sessionId) => {
  const response = await api.get(`/chat/sessions/${sessionId}`);
  return response.data;
};

export const deleteChatSession = async (sessionId) => {
  const response = await api.delete(`/chat/sessions/${sessionId}`);
  return response.data;
};

export const sendMessageToSession = async (sessionId, content, preferredProvider = null) => {
  const payload = { content };
  if (preferredProvider) payload.preferred_provider = preferredProvider;
  const response = await api.post(`/chat/sessions/${sessionId}/messages`, payload);
  return response.data;
};
