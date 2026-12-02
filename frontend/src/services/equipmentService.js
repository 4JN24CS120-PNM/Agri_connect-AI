import api from './api';

export const EQUIPMENT_CATEGORIES = [
  'Tractors & Machinery',
  'Harvesting Equipment',
  'Irrigation Equipment',
  'Crop Protection Sprayers',
  'Seed Drills & Planters',
  'Farming Tools',
  'Solar & Power Equipment',
  'Seeds & Inputs',
  'Other'
];

export const EQUIPMENT_CONDITIONS = [
  'New',
  'Like New',
  'Good',
  'Fair',
  'Refurbished'
];

export const equipmentService = {
  listEquipment: async (params = {}) => {
    const res = await api.get('/equipment', { params });
    return res.data;
  },

  getEquipmentDetail: async (id) => {
    const res = await api.get(`/equipment/${id}`);
    return res.data;
  },

  uploadPhoto: async (file) => {
    const formData = new FormData();
    formData.append('file', file);
    const res = await api.post('/equipment/upload-image', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    });
    return res.data;
  },

  createEquipment: async (payload) => {
    const res = await api.post('/equipment', payload);
    return res.data;
  },

  updateEquipment: async (id, payload) => {
    const res = await api.put(`/equipment/${id}`, payload);
    return res.data;
  },

  updateAvailability: async (id, payload) => {
    const res = await api.patch(`/equipment/${id}/availability`, payload);
    return res.data;
  },

  deactivateEquipment: async (id) => {
    const res = await api.delete(`/equipment/${id}`);
    return res.data;
  },

  listMyEquipment: async (includeInactive = true) => {
    const res = await api.get('/equipment/owner/my-equipment', {
      params: { include_inactive: includeInactive }
    });
    return res.data;
  },

  submitRentalRequest: async (equipmentId, payload) => {
    const res = await api.post(`/equipment/${equipmentId}/rent`, payload);
    return res.data;
  },

  submitPurchaseRequest: async (equipmentId, payload) => {
    const res = await api.post(`/equipment/${equipmentId}/purchase`, payload);
    return res.data;
  },

  listIncomingRequests: async (params = {}) => {
    const res = await api.get('/equipment/requests/incoming', { params });
    return res.data;
  },

  listMyBookings: async () => {
    const res = await api.get('/equipment/requests/my-bookings');
    return res.data;
  },

  approveRequest: async (orderId, notes = '') => {
    const res = await api.post(`/equipment/requests/${orderId}/approve`, { notes });
    return res.data;
  },

  rejectRequest: async (orderId, reason = '') => {
    const res = await api.post(`/equipment/requests/${orderId}/reject`, { reason });
    return res.data;
  },

  confirmBooking: async (orderId, notes = '') => {
    const res = await api.post(`/equipment/requests/${orderId}/confirm`, { notes });
    return res.data;
  },

  confirmHandover: async (orderId, notes = '') => {
    const res = await api.post(`/equipment/requests/${orderId}/handover`, { notes });
    return res.data;
  },

  confirmReturn: async (orderId, payload = {}) => {
    const res = await api.post(`/equipment/requests/${orderId}/return`, payload);
    return res.data;
  },

  completeBooking: async (orderId, notes = '') => {
    const res = await api.post(`/equipment/requests/${orderId}/complete`, { notes });
    return res.data;
  },

  cancelBooking: async (orderId, reason = '') => {
    const res = await api.post(`/equipment/requests/${orderId}/cancel`, { reason });
    return res.data;
  },

  listMaintenanceLogs: async (equipmentId) => {
    const res = await api.get(`/equipment/${equipmentId}/maintenance`);
    return res.data;
  },

  addMaintenanceLog: async (equipmentId, payload) => {
    const res = await api.post(`/equipment/${equipmentId}/maintenance`, payload);
    return res.data;
  }
};
