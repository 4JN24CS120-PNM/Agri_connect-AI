import api from './api';

export const biddingService = {
  placeBid: async (bidData) => {
    const response = await api.post('/bids', bidData);
    return response.data;
  },

  acceptBid: async (bidId, notesOrPayload = '') => {
    const payload =
      typeof notesOrPayload === 'string'
        ? { bid_id: bidId, notes: notesOrPayload }
        : { bid_id: bidId, ...notesOrPayload };
    const response = await api.post(`/bids/${bidId}/accept`, payload);
    return response.data;
  },

  rejectBid: async (bidId, reason = 'Farmer selected another offer') => {
    const response = await api.post(`/bids/${bidId}/reject`, { reason });
    return response.data;
  },

  getListingBids: async (listingId) => {
    const response = await api.get(`/bids/listing/${listingId}`);
    return response.data;
  },

  compareListingBids: async (listingId) => {
    const response = await api.get(`/bids/listing/${listingId}/compare`);
    return response.data;
  },

  getFarmerReceivedBids: async () => {
    const response = await api.get('/farmer/bids');
    return response.data;
  },

  getMyBids: async () => {
    const response = await api.get('/bids/my-bids');
    return response.data;
  },

  getFarmerOrders: async () => {
    const response = await api.get('/farmer/orders');
    return response.data;
  },

  getBuyerOrders: async () => {
    const response = await api.get('/buyer/orders');
    return response.data;
  },

  confirmOrder: async (orderId, payload = {}) => {
    const response = await api.post(`/orders/${orderId}/confirm`, payload);
    return response.data;
  },

  requestPickupChange: async (orderId, payload) => {
    const response = await api.post(`/orders/${orderId}/request-pickup-change`, payload);
    return response.data;
  },

  schedulePickup: async (orderId, payload) => {
    const response = await api.post(`/orders/${orderId}/schedule-pickup`, payload);
    return response.data;
  },

  confirmHandover: async (orderId, payload = {}) => {
    const response = await api.post(`/orders/${orderId}/confirm-handover`, payload);
    return response.data;
  },

  confirmDelivery: async (orderId, payload = {}) => {
    const response = await api.post(`/orders/${orderId}/confirm-delivery`, payload);
    return response.data;
  },

  cancelOrder: async (orderId, reason) => {
    const response = await api.post(`/orders/${orderId}/cancel`, { reason });
    return response.data;
  }
};
