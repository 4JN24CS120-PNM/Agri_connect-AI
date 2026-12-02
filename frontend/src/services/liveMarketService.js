import api from './api';

export const liveMarketService = {
  searchLivePrices: async ({ crop, state, district, market, variety, forceRefresh = false }) => {
    const params = { crop };
    if (state) params.state = state;
    if (district) params.district = district;
    if (market) params.market = market;
    if (variety) params.variety = variety;
    if (forceRefresh) params.force_refresh = true;
    const response = await api.get('/live-crop-prices/search', { params });
    return response.data;
  },

  getSources: async (checkLive = false) => {
    const response = await api.get('/live-crop-prices/sources', {
      params: { check_live: checkLive },
    });
    return response.data;
  },

  refreshSources: async () => {
    const response = await api.post('/live-crop-prices/refresh');
    return response.data;
  },

  getPriceHistory: async ({ crop, state, market, limit = 200 }) => {
    const params = { crop, limit };
    if (state) params.state = state;
    if (market) params.market = market;
    const response = await api.get('/live-crop-prices/history', { params });
    return response.data;
  },

  aiExplainLivePrices: async ({ question, cropName, state, district, market, language = 'en' }) => {
    const response = await api.post('/live-crop-prices/ai-explain', {
      question: question || undefined,
      crop_name: cropName || undefined,
      state: state || undefined,
      district: district || undefined,
      market: market || undefined,
      language,
    });
    return response.data;
  },
};
