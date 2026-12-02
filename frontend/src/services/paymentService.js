import { load } from '@cashfreepayments/cashfree-js';
import api from './api';

export const paymentService = {
  getGatewayStatus: async () => {
    const res = await api.get('/payments/cashfree/status');
    return res.data;
  },

  listMyPayments: async (paymentType = 'ALL') => {
    const res = await api.get('/payments/my', {
      params: paymentType !== 'ALL' ? { payment_type: paymentType } : {},
    });
    return res.data;
  },

  listFarmerCropSaleOrders: async () => {
    const res = await api.get('/payments/seller/crop-orders');
    return res.data;
  },

  listOwnerEquipmentSaleOrders: async () => {
    const res = await api.get('/payments/seller/equipment-orders');
    return res.data;
  },

  previewEquipmentPurchase: async (productId, quantity = 1, pointsToRedeem = 0) => {
    const res = await api.post(`/payments/equipment/${productId}/preview`, null, {
      params: { quantity, points_to_redeem: pointsToRedeem },
    });
    return res.data;
  },

  initiateEquipmentBuyNow: async (productId, payload) => {
    const res = await api.post(`/payments/equipment/${productId}/buy-now`, payload);
    return res.data;
  },

  retryEquipmentPayment: async (orderId) => {
    const res = await api.post(`/payments/equipment/orders/${orderId}/retry`);
    return res.data;
  },

  previewCropAuctionPayment: async (transactionId) => {
    const res = await api.get(`/payments/auction/${transactionId}/preview`);
    return res.data;
  },

  initiateCropAuctionPayment: async (transactionId) => {
    const res = await api.post(`/payments/auction/${transactionId}/initiate`);
    return res.data;
  },

  previewDirectCropPurchase: async (listingId, quantity = 1) => {
    const res = await api.post(`/payments/crops/${listingId}/preview`, null, {
      params: { quantity },
    });
    return res.data;
  },

  initiateDirectCropBuyNow: async (listingId, payload) => {
    const res = await api.post(`/payments/crops/${listingId}/buy-now`, payload);
    return res.data;
  },

  listFarmerIncomingOrders: async () => {
    const res = await api.get('/payments/farmer/incoming-orders');
    return res.data;
  },

  updateFarmerOrderStatus: async (orderId, payload) => {
    const res = await api.post(`/payments/farmer/orders/${orderId}/status`, payload);
    return res.data;
  },

  listBuyerPurchases: async () => {
    const res = await api.get('/payments/buyer/purchases');
    return res.data;
  },

  verifyOrderPayment: async (cashfreeOrderId) => {
    const res = await api.post('/payments/verify', { cashfree_order_id: cashfreeOrderId });
    return res.data;
  },

  createRefund: async (paymentId, payload) => {
    const res = await api.post(`/payments/${paymentId}/refund`, payload);
    return res.data;
  },

  onboardVendor: async (payload) => {
    const res = await api.post('/payments/vendors/onboard', payload);
    return res.data;
  },

  getMyVendorProfile: async () => {
    const res = await api.get('/payments/vendors/me');
    return res.data;
  },

  getAdminPaymentsOverview: async () => {
    const res = await api.get('/payments/admin/overview');
    return res.data;
  },

  /**
   * Launch Cashfree Drop-in / Modal Checkout v3 SDK cleanly.
   * Never trusts client redirect status on its own: always triggers backend /verify afterwards.
   */
  openCashfreeCheckout: async ({ paymentSessionId, checkoutMode = 'sandbox', returnUrl }) => {
    const cashfree = await load({ mode: checkoutMode === 'production' ? 'production' : 'sandbox' });
    const result = await cashfree.checkout({
      paymentSessionId,
      returnUrl,
      redirectTarget: '_modal',
    });
    return result;
  },
};
