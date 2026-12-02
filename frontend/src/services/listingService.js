import api from './api';

export const listingService = {
  getListings: async (params = {}) => {
    const response = await api.get('/listings', { params });
    return response.data;
  },

  getListingDetail: async (id) => {
    const response = await api.get(`/listings/${id}`);
    return response.data;
  },

  getFarmerAuctionDetail: async (id) => {
    const response = await api.get(`/listings/${id}/auction`);
    return response.data;
  },

  createListing: async (listingData) => {
    const response = await api.post('/listings', listingData);
    return response.data;
  },

  updateListing: async (id, updateData) => {
    const response = await api.put(`/listings/${id}`, updateData);
    return response.data;
  },

  deleteListing: async (id) => {
    const response = await api.delete(`/listings/${id}`);
    return response.data;
  },

  uploadImage: async (file) => {
    const formData = new FormData();
    formData.append('file', file);
    const response = await api.post('/listings/upload-image', formData, {
      headers: {
        'Content-Type': 'multipart/form-data'
      }
    });
    return response.data;
  }
};
