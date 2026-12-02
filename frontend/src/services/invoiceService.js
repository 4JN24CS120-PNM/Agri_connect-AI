import api from './api';

export const invoiceService = {
  listMyInvoices: async ({ search = '', payment_status = 'ALL', payment_type = 'ALL' } = {}) => {
    const params = new URLSearchParams();
    if (search && search.trim()) params.append('search', search.trim());
    if (payment_status && payment_status !== 'ALL') params.append('payment_status', payment_status);
    if (payment_type && payment_type !== 'ALL') params.append('payment_type', payment_type);
    const res = await api.get(`/invoices/my?${params.toString()}`);
    return res.data;
  },

  listAdminInvoices: async ({ search = '', payment_status = 'ALL', payment_type = 'ALL' } = {}) => {
    const params = new URLSearchParams();
    if (search && search.trim()) params.append('search', search.trim());
    if (payment_status && payment_status !== 'ALL') params.append('payment_status', payment_status);
    if (payment_type && payment_type !== 'ALL') params.append('payment_type', payment_type);
    const res = await api.get(`/invoices/admin/list?${params.toString()}`);
    return res.data;
  },

  getByPaymentId: async (paymentId) => {
    const res = await api.get(`/invoices/by-payment/${paymentId}`);
    return res.data;
  },

  getByCropOrderId: async (transactionId) => {
    const res = await api.get(`/invoices/by-crop-order/${transactionId}`);
    return res.data;
  },

  getByEquipmentOrderId: async (orderId) => {
    const res = await api.get(`/invoices/by-equipment-order/${orderId}`);
    return res.data;
  },

  getDetails: async (invoiceId) => {
    const res = await api.get(`/invoices/${invoiceId}`);
    return res.data;
  },

  downloadPdfBlob: async (invoiceId, fallbackFilename = null) => {
    const res = await api.get(`/invoices/${invoiceId}/download`, {
      responseType: 'blob',
    });
    const contentDisp = res.headers?.['content-disposition'] || '';
    const match = contentDisp.match(/filename="?([^"]+)"?/i);
    const filename = match?.[1] || fallbackFilename || `AgriConnect_Receipt_${invoiceId}.pdf`;
    const blob = new Blob([res.data], { type: 'application/pdf' });
    const url = window.URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', filename);
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(() => window.URL.revokeObjectURL(url), 10000);
    return filename;
  },

  downloadByCropOrder: async (transactionId) => {
    const inv = await invoiceService.getByCropOrderId(transactionId);
    return invoiceService.downloadPdfBlob(inv.id, `${inv.invoice_number}.pdf`);
  },

  downloadByEquipmentOrder: async (orderId) => {
    const inv = await invoiceService.getByEquipmentOrderId(orderId);
    return invoiceService.downloadPdfBlob(inv.id, `${inv.invoice_number}.pdf`);
  },

  downloadByPaymentId: async (paymentId) => {
    const inv = await invoiceService.getByPaymentId(paymentId);
    return invoiceService.downloadPdfBlob(inv.id, `${inv.invoice_number}.pdf`);
  },
};

export default invoiceService;
