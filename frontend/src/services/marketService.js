import api from './api';

export const marketService = {
  getMarketPrices: async (params = {}) => {
    const response = await api.get('/market-prices', { params });
    return response.data;
  },

  getCropSummary: async (cropName = 'Tomato') => {
    const response = await api.get('/market-prices/summary', { params: { crop_name: cropName } });
    return response.data;
  },

  getRecommendation: async (recommendationParams) => {
    const response = await api.post('/market-prices/recommend', recommendationParams);
    return response.data;
  },

  importCsv: async (file) => {
    const formData = new FormData();
    formData.append('file', file);
    const response = await api.post('/market-prices/import-csv', formData, {
      headers: {
        'Content-Type': 'multipart/form-data'
      }
    });
    return response.data;
  },

  getLocationCatalog: async ({ state, district } = {}) => {
    const params = {};
    if (state) params.state = state;
    if (district) params.district = district;
    const response = await api.get('/market-prices/locations/catalog', { params });
    return response.data;
  },

  searchPlaces: async ({ q, state, district, taluk, limit = 8 }) => {
    const params = { q, limit };
    if (state) params.state = state;
    if (district) params.district = district;
    if (taluk) params.taluk = taluk;
    const response = await api.get('/market-prices/locations/places', { params });
    return response.data;
  },

  validateLocation: async (payload) => {
    const response = await api.post('/market-prices/locations/validate', payload);
    return response.data;
  },

  reverseGeocode: async (latitude, longitude) => {
    const response = await api.post('/market-prices/location/reverse-geocode', {
      latitude,
      longitude
    });
    return response.data;
  },

  findNearbyMandis: async ({ state, district, cropName, latitude, longitude, limit = 20 }) => {
    const response = await api.post('/market-prices/nearby-mandis', {
      state: state || undefined,
      district: district || undefined,
      crop_name: cropName || undefined,
      latitude: latitude ?? undefined,
      longitude: longitude ?? undefined,
      limit
    });
    return response.data;
  },

  getLocationIntelligence: async ({ cropName, state, district, marketName, taluk, village } = {}) => {
    const params = {};
    if (cropName) params.crop_name = cropName;
    if (state) params.state = state;
    if (district) params.district = district;
    if (marketName) params.market_name = marketName;
    if (taluk) params.taluk = taluk;
    if (village) params.village = village;
    const response = await api.get('/market-prices/intelligence', { params });
    return response.data;
  },

  getSavedLocationPreference: async () => {
    const response = await api.get('/market-prices/location-preference');
    return response.data;
  },

  saveLocationPreference: async (payload) => {
    const response = await api.put('/market-prices/location-preference', payload);
    return response.data;
  }
};
