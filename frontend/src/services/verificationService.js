import api from './api';

export const verificationService = {
  // User endpoints
  getMyVerification: async () => {
    const res = await api.get('/verification/me');
    return res.data;
  },

  uploadDocument: async (file, documentType, documentNumber = null, expiryDate = null) => {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('document_type', documentType);
    if (documentNumber) {
      formData.append('document_number', documentNumber);
    }
    if (expiryDate) {
      formData.append('expiry_date', expiryDate);
    }
    const res = await api.post('/verification/documents', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return res.data;
  },

  getDocumentPreviewToken: async (docId) => {
    const res = await api.get(`/verification/documents/${docId}/preview-token`);
    return res.data;
  },

  getAuthorizedPreviewUrl: async (docId) => {
    const res = await api.get(`/verification/documents/${docId}/preview-token`);
    const baseRoot = (import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api').replace(/\/api\/?$/, '');
    return `${baseRoot}${res.data.preview_url}`;
  },

  getDocumentPreviewUrl: (docId) => {
    const baseUrl = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api';
    return `${baseUrl}/verification/documents/${docId}/preview`;
  },

  // Admin endpoints
  getAdminVerificationList: async (role = null, status = null, search = '') => {
    const params = new URLSearchParams();
    if (role && role !== 'ALL') params.append('role', role);
    if (status && status !== 'ALL') params.append('status', status);
    if (search && search.trim()) params.append('search', search.trim());

    const res = await api.get(`/verification/admin/list?${params.toString()}`);
    return res.data;
  },

  getAdminVerificationDetail: async (verificationId) => {
    const res = await api.get(`/verification/admin/${verificationId}`);
    return res.data;
  },

  adminAction: async (verificationId, action, reason = null, notes = null) => {
    const payload = { action, reason, notes };
    const res = await api.post(`/verification/admin/${verificationId}/action`, payload);
    return res.data;
  },

  // Super-Admin Administrator Account Request endpoints
  getAdminAccountRequests: async (status = null, search = '') => {
    const params = new URLSearchParams();
    if (status && status !== 'ALL') params.append('status', status);
    if (search && search.trim()) params.append('search', search.trim());
    const res = await api.get(`/verification/admin/admin-requests?${params.toString()}`);
    return res.data;
  },

  getAdminRequestDocPreviewUrl: async (reqId) => {
    const res = await api.get(`/verification/admin/admin-requests/${reqId}/document-preview-token`);
    const baseRoot = (import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api').replace(/\/api\/?$/, '');
    return `${baseRoot}${res.data.preview_url}`;
  },

  adminAccountRequestAction: async (reqId, action, reason = null, notes = null, grantSuperAdmin = false) => {
    const res = await api.post(`/verification/admin/admin-requests/${reqId}/action`, {
      action,
      reason,
      notes,
      grant_super_admin: grantSuperAdmin,
    });
    return res.data;
  },
};

export default verificationService;
