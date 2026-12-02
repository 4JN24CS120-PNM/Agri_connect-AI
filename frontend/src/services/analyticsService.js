import api from './api';

export const analyticsService = {
  getFarmerAnalytics: async () => {
    const res = await api.get('/analytics/farmer');
    return res.data;
  },
  getBuyerAnalytics: async () => {
    const res = await api.get('/analytics/buyer');
    return res.data;
  },
  getWarehouseAnalytics: async () => {
    const res = await api.get('/analytics/warehouse');
    return res.data;
  },
  getTransportAnalytics: async () => {
    const res = await api.get('/analytics/transport');
    return res.data;
  },
};
