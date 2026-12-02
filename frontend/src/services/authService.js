import api from './api';

export const authService = {
  login: async (credentials) => {
    const response = await api.post('/auth/login', credentials);
    if (response.data && response.data.access_token) {
      localStorage.setItem('agriconnect_token', response.data.access_token);
      localStorage.setItem('agriconnect_user', JSON.stringify(response.data));
    }
    return response.data;
  },

  register: async (userData) => {
    const response = await api.post('/auth/register', userData);
    if (response.data && response.data.access_token) {
      localStorage.setItem('agriconnect_token', response.data.access_token);
      localStorage.setItem('agriconnect_user', JSON.stringify(response.data));
    }
    return response.data;
  },

  submitAdminRequest: async (formData) => {
    const response = await api.post('/auth/admin-request', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  },

  logout: () => {
    localStorage.removeItem('agriconnect_token');
    localStorage.removeItem('agriconnect_user');
  },

  getCurrentUser: () => {
    const userStr = localStorage.getItem('agriconnect_user');
    try {
      return userStr ? JSON.parse(userStr) : null;
    } catch {
      return null;
    }
  },

  getProfile: async () => {
    const response = await api.get('/auth/me');
    return response.data;
  },

  updateProfile: async (profileData) => {
    const response = await api.put('/auth/me', profileData);
    return response.data;
  },

  requestMockOtp: async (mobile) => {
    const response = await api.post('/auth/otp/request', { mobile });
    return response.data;
  },

  verifyMockOtp: async (mobile, otp) => {
    const response = await api.post('/auth/otp/verify', { mobile, otp });
    return response.data;
  }
};
