import React, { useState, useEffect } from 'react';
import {
  ShieldCheck,
  ShieldAlert,
  Clock,
  CheckCircle2,
  AlertTriangle,
  Upload,
  FileText,
  Eye,
  RefreshCw,
  X,
  FileCheck,
  Calendar,
  AlertCircle
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import verificationService from '../../services/verificationService';

const STATUS_CONFIG = {
  APPROVED: {
    label: 'Verified Account',
    color: 'bg-emerald-50 text-emerald-700 border-emerald-200',
    badgeColor: 'bg-emerald-600 text-white',
    icon: CheckCircle2,
    desc: 'Your identity and credentials have been verified by the AgriConnect administration. You have full access to platform features.'
  },
  PENDING_REVIEW: {
    label: 'Pending Review',
    color: 'bg-blue-50 text-blue-700 border-blue-200',
    badgeColor: 'bg-blue-600 text-white',
    icon: Clock,
    desc: 'Your documents have been submitted and are queued for administrator review.'
  },
  UNDER_REVIEW: {
    label: 'Under Review',
    color: 'bg-amber-50 text-amber-700 border-amber-200',
    badgeColor: 'bg-amber-600 text-white',
    icon: Clock,
    desc: 'An administrator is currently reviewing your uploaded credentials.'
  },
  RESUBMISSION_REQUIRED: {
    label: 'Resubmission Requested',
    color: 'bg-orange-50 text-orange-700 border-orange-200',
    badgeColor: 'bg-orange-600 text-white',
    icon: AlertTriangle,
    desc: 'The administrator requested corrections or additional documents. Please see the feedback below.'
  },
  REJECTED: {
    label: 'Verification Rejected',
    color: 'bg-rose-50 text-rose-700 border-rose-200',
    badgeColor: 'bg-rose-600 text-white',
    icon: ShieldAlert,
    desc: 'Your submitted documents could not be approved. Please review the administrator feedback below and upload valid documentation.'
  },
  NOT_SUBMITTED: {
    label: 'Documents Not Submitted',
    color: 'bg-gray-50 text-gray-700 border-gray-200',
    badgeColor: 'bg-gray-600 text-white',
    icon: FileText,
    desc: 'Please upload the required verification documents to unlock your verified status badge on the marketplace.'
  }
};

export default function DocumentVerificationCard({ onStatusChange }) {
  const { user } = useAuth();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');
  const [successMsg, setSuccessMsg] = useState('');

  // Upload Form State
  const [selectedType, setSelectedType] = useState('');
  const [customType, setCustomType] = useState('');
  const [docNumber, setDocNumber] = useState('');
  const [expiryDate, setExpiryDate] = useState('');
  const [selectedFile, setSelectedFile] = useState(null);

  // Preview Modal
  const [previewDoc, setPreviewDoc] = useState(null);

  const openSecurePreview = async (doc) => {
    try {
      const authorizedUrl = await verificationService.getAuthorizedPreviewUrl(doc.id);
      setPreviewDoc({ ...doc, authorizedUrl });
    } catch (err) {
      setErrorMsg(err.response?.data?.detail || 'Failed to authorize secure document preview.');
    }
  };

  const fetchVerification = async () => {
    try {
      setLoading(true);
      setErrorMsg('');
      const res = await verificationService.getMyVerification();
      setData(res);
      if (res.required_documents?.length > 0 && !selectedType) {
        setSelectedType(res.required_documents[0].type);
      }
      if (onStatusChange) {
        onStatusChange(res.verification_status);
      }
    } catch (err) {
      console.error('Failed to load verification:', err);
      setErrorMsg(err.response?.data?.detail || 'Failed to fetch verification status.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchVerification();
  }, []);

  const handleFileChange = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;

    if (file.size > 10 * 1024 * 1024) {
      setErrorMsg('File exceeds maximum size limit of 10MB.');
      e.target.value = null;
      return;
    }

    const allowed = ['application/pdf', 'image/jpeg', 'image/png', 'image/webp'];
    if (!allowed.includes(file.type)) {
      setErrorMsg('Unsupported format. Allowed formats: PDF, JPG, PNG, WEBP.');
      e.target.value = null;
      return;
    }

    setErrorMsg('');
    setSelectedFile(file);
  };

  const handleUploadSubmit = async (e) => {
    e.preventDefault();
    setErrorMsg('');
    setSuccessMsg('');

    const finalDocType = selectedType === 'OTHER' ? customType.trim() : selectedType;
    if (!finalDocType) {
      setErrorMsg('Please select or specify a document type.');
      return;
    }
    if (!selectedFile) {
      setErrorMsg('Please select a document file to upload.');
      return;
    }

    try {
      setUploading(true);
      await verificationService.uploadDocument(
        selectedFile,
        finalDocType,
        docNumber.trim() || null,
        expiryDate || null
      );
      setSuccessMsg('Document successfully uploaded and queued for review!');
      setSelectedFile(null);
      setDocNumber('');
      setExpiryDate('');
      setCustomType('');
      // reset file input
      const fileInput = document.getElementById('verification-file-input');
      if (fileInput) fileInput.value = '';
      await fetchVerification();
    } catch (err) {
      console.error('Upload error:', err);
      setErrorMsg(err.response?.data?.detail || 'Failed to upload document.');
    } finally {
      setUploading(false);
    }
  };

  if (loading) {
    return (
      <div className="bg-white p-6 rounded-2xl border border-earth-border shadow-xs flex items-center justify-center gap-2 text-gray-500">
        <RefreshCw className="w-5 h-5 animate-spin text-forest" />
        <span>Loading verification credentials...</span>
      </div>
    );
  }

  const status = data?.verification_status || 'NOT_SUBMITTED';
  const cfg = STATUS_CONFIG[status] || STATUS_CONFIG.NOT_SUBMITTED;
  const StatusIcon = cfg.icon;

  return (
    <div className="bg-white rounded-2xl border border-earth-border shadow-xs overflow-hidden space-y-6">
      {/* Top Banner */}
      <div className={`p-6 border-b ${cfg.color} flex flex-col md:flex-row md:items-center justify-between gap-4`}>
        <div className="flex items-start gap-3">
          <div className="p-3 bg-white/80 rounded-xl shadow-xs">
            <StatusIcon className="w-6 h-6 text-current" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h2 className="text-lg font-black text-gray-900">Document Verification</h2>
              <span className={`px-2.5 py-0.5 rounded-full text-xs font-bold ${cfg.badgeColor}`}>
                {cfg.label}
              </span>
            </div>
            <p className="text-xs text-gray-600 mt-1 max-w-2xl">{cfg.desc}</p>
          </div>
        </div>

        <button
          onClick={fetchVerification}
          className="self-start md:self-auto px-3 py-1.5 bg-white text-gray-700 hover:text-gray-900 rounded-lg text-xs font-semibold border border-gray-200 flex items-center gap-1.5 shadow-xs transition-colors"
        >
          <RefreshCw className="w-3.5 h-3.5" />
          Refresh Status
        </button>
      </div>

      {/* Review Feedback Alert (If Rejected or Resubmission Requested) */}
      {(status === 'REJECTED' || status === 'RESUBMISSION_REQUIRED') && data?.rejection_reason && (
        <div className="mx-6 p-4 rounded-xl bg-rose-50 border border-rose-200 text-rose-800">
          <div className="flex items-center gap-2 font-bold text-xs">
            <AlertCircle className="w-4 h-4 text-rose-600" />
            <span>Administrator Feedback & Instructions</span>
          </div>
          <p className="mt-1 text-xs text-rose-700 leading-relaxed font-medium">
            "{data.rejection_reason}"
          </p>
          <p className="mt-2 text-[11px] text-rose-600">
            Please replace the affected document using the upload form below.
          </p>
        </div>
      )}

      {errorMsg && (
        <div className="mx-6 p-3 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-xs font-medium">
          {errorMsg}
        </div>
      )}

      {successMsg && (
        <div className="mx-6 p-3 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-700 text-xs font-medium">
          {successMsg}
        </div>
      )}

      <div className="px-6 pb-6 space-y-6">
        {/* Upload Form */}
        <div className="bg-earth-subtle/40 p-5 rounded-2xl border border-earth-border">
          <h3 className="text-sm font-bold text-gray-900 mb-1 flex items-center gap-1.5">
            <Upload className="w-4 h-4 text-forest" />
            Upload Document for Verification
          </h3>
          <p className="text-xs text-gray-500 mb-4">
            Upload PDF, JPG, PNG or WEBP (up to 10MB). Documents are stored securely and reviewed exclusively by authorized platform administrators.
          </p>

          <form onSubmit={handleUploadSubmit} className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-bold text-gray-700 mb-1">
                  Document Type *
                </label>
                <select
                  value={selectedType}
                  onChange={(e) => setSelectedType(e.target.value)}
                  className="w-full text-xs rounded-xl border border-earth-border bg-white p-2.5 font-medium focus:ring-2 focus:ring-forest focus:outline-none"
                  required
                >
                  {data?.required_documents?.map((doc) => (
                    <option key={doc.type} value={doc.type}>
                      {doc.label}
                    </option>
                  ))}
                  <option value="OTHER">Other Recognized Identity/Document</option>
                </select>
              </div>

              {selectedType === 'OTHER' && (
                <div>
                  <label className="block text-xs font-bold text-gray-700 mb-1">
                    Specify Document Name *
                  </label>
                  <input
                    type="text"
                    value={customType}
                    onChange={(e) => setCustomType(e.target.value)}
                    placeholder="e.g. Village Panchayat Certificate"
                    className="w-full text-xs rounded-xl border border-earth-border bg-white p-2.5 font-medium focus:ring-2 focus:ring-forest focus:outline-none"
                    required
                  />
                </div>
              )}

              <div>
                <label className="block text-xs font-bold text-gray-700 mb-1">
                  Document / Certificate Number (Optional)
                </label>
                <input
                  type="text"
                  value={docNumber}
                  onChange={(e) => setDocNumber(e.target.value)}
                  placeholder="e.g. KA-2024-FPO-9843"
                  className="w-full text-xs rounded-xl border border-earth-border bg-white p-2.5 font-medium focus:ring-2 focus:ring-forest focus:outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-gray-700 mb-1">
                  Document Expiry Date (If applicable)
                </label>
                <input
                  type="date"
                  value={expiryDate}
                  onChange={(e) => setExpiryDate(e.target.value)}
                  className="w-full text-xs rounded-xl border border-earth-border bg-white p-2.5 font-medium focus:ring-2 focus:ring-forest focus:outline-none"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-bold text-gray-700 mb-1">
                Select File (PDF, PNG, JPG, WEBP — Max 10MB) *
              </label>
              <input
                id="verification-file-input"
                type="file"
                accept=".pdf,.jpg,.jpeg,.png,.webp"
                onChange={handleFileChange}
                className="w-full text-xs text-gray-600 file:mr-3 file:py-2 file:px-4 file:rounded-xl file:border-0 file:text-xs file:font-bold file:bg-forest file:text-white hover:file:bg-forest-light cursor-pointer"
                required
              />
            </div>

            <button
              type="submit"
              disabled={uploading || !selectedFile}
              className="px-5 py-2.5 bg-forest hover:bg-forest-light text-white text-xs font-bold rounded-xl shadow-xs transition-colors flex items-center gap-2 disabled:opacity-50"
            >
              {uploading ? (
                <>
                  <RefreshCw className="w-4 h-4 animate-spin" />
                  <span>Uploading securely...</span>
                </>
              ) : (
                <>
                  <Upload className="w-4 h-4" />
                  <span>Submit Document for Review</span>
                </>
              )}
            </button>
          </form>
        </div>

        {/* Uploaded Documents List */}
        <div>
          <h3 className="text-sm font-bold text-gray-900 mb-3 flex items-center justify-between">
            <span className="flex items-center gap-1.5">
              <FileCheck className="w-4 h-4 text-forest" />
              Uploaded Credentials & Documents ({data?.documents?.length || 0})
            </span>
          </h3>

          {!data?.documents || data.documents.length === 0 ? (
            <div className="p-8 text-center bg-gray-50 rounded-2xl border border-dashed border-gray-200">
              <FileText className="w-8 h-8 mx-auto text-gray-400 mb-2" />
              <p className="text-xs font-bold text-gray-600">No verification documents uploaded yet.</p>
              <p className="text-[11px] text-gray-400 mt-0.5">
                Upload your primary role credentials above to begin the verification review process.
              </p>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {data.documents.map((doc) => {
                const docCfg = STATUS_CONFIG[doc.status] || STATUS_CONFIG.PENDING_REVIEW;
                const DocIcon = docCfg.icon;
                return (
                  <div
                    key={doc.id}
                    className="p-4 rounded-xl border border-earth-border bg-white shadow-xs hover:border-forest/40 transition-all flex flex-col justify-between space-y-3"
                  >
                    <div>
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <span className="text-[10px] font-bold uppercase tracking-wider text-forest">
                            {doc.document_type?.replace(/_/g, ' ')}
                          </span>
                          <h4 className="text-xs font-bold text-gray-900 truncate max-w-[200px]" title={doc.file_name}>
                            {doc.file_name}
                          </h4>
                        </div>
                        <span className={`px-2 py-0.5 rounded-md text-[10px] font-bold ${docCfg.badgeColor}`}>
                          {docCfg.label}
                        </span>
                      </div>

                      {doc.document_number && (
                        <p className="text-[11px] text-gray-500 mt-1">
                          Ref: <span className="font-semibold text-gray-700">{doc.document_number}</span>
                        </p>
                      )}

                      <div className="flex items-center gap-3 text-[10px] text-gray-400 mt-2">
                        <span>{(doc.file_size / 1024).toFixed(0)} KB</span>
                        <span>•</span>
                        <span>{new Date(doc.created_at).toLocaleDateString()}</span>
                        {doc.expiry_date && (
                          <>
                            <span>•</span>
                            <span className="flex items-center gap-0.5">
                              <Calendar className="w-3 h-3" />
                              Expires: {new Date(doc.expiry_date).toLocaleDateString()}
                            </span>
                          </>
                        )}
                      </div>

                      {doc.admin_feedback && (
                        <div className="mt-2 p-2 rounded-lg bg-rose-50 border border-rose-200 text-rose-700 text-[11px]">
                          <strong>Reviewer Feedback:</strong> {doc.admin_feedback}
                        </div>
                      )}
                    </div>

                    <div className="pt-2 border-t border-gray-100 flex items-center justify-between">
                      <button
                        onClick={() => openSecurePreview(doc)}
                        className="text-xs font-semibold text-forest hover:text-forest-light flex items-center gap-1"
                      >
                        <Eye className="w-3.5 h-3.5" />
                        Preview Document
                      </button>

                      {['REJECTED', 'RESUBMISSION_REQUIRED'].includes(doc.status) && (
                        <button
                          onClick={() => {
                            setSelectedType(doc.document_type);
                            window.scrollTo({ top: 300, behavior: 'smooth' });
                          }}
                          className="text-[11px] font-bold text-amber-700 hover:text-amber-800 flex items-center gap-1"
                        >
                          <RefreshCw className="w-3 h-3" />
                          Replace
                        </button>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Audit Log Timeline */}
        {data?.audit_logs && data.audit_logs.length > 0 && (
          <div className="pt-4 border-t border-earth-border">
            <h4 className="text-xs font-bold text-gray-700 mb-2">Verification Review History</h4>
            <div className="space-y-2">
              {data.audit_logs.map((log) => (
                <div key={log.id} className="p-2.5 rounded-xl bg-gray-50 border border-gray-100 text-xs flex justify-between items-start">
                  <div>
                    <span className="font-bold text-gray-900">{log.action?.replace(/_/g, ' ')}</span>
                    {log.reason && (
                      <p className="text-[11px] text-gray-600 mt-0.5">{log.reason}</p>
                    )}
                  </div>
                  <span className="text-[10px] text-gray-400 whitespace-nowrap">
                    {new Date(log.created_at).toLocaleString()}
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Secure Document Preview Modal */}
      {previewDoc && (
        <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-4xl w-full max-h-[90vh] flex flex-col shadow-2xl overflow-hidden">
            <div className="p-4 border-b border-earth-border flex items-center justify-between bg-earth-subtle/50">
              <div>
                <h3 className="text-sm font-bold text-gray-900">{previewDoc.file_name}</h3>
                <p className="text-xs text-gray-500">
                  {previewDoc.document_type?.replace(/_/g, ' ')} • Authorized Document Preview
                </p>
              </div>
              <button
                onClick={() => setPreviewDoc(null)}
                className="p-1.5 rounded-lg text-gray-400 hover:text-gray-700 hover:bg-gray-100 transition-colors"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="p-4 flex-1 overflow-auto bg-gray-100 flex items-center justify-center min-h-[400px]">
              {previewDoc.mime_type === 'application/pdf' ? (
                <iframe
                  src={previewDoc.authorizedUrl}
                  title="Document Preview"
                  className="w-full h-[600px] rounded-xl border border-gray-300 bg-white"
                />
              ) : (
                <img
                  src={previewDoc.authorizedUrl}
                  alt="Document Preview"
                  className="max-h-[600px] object-contain rounded-xl shadow-xs"
                />
              )}
            </div>

            <div className="p-3 border-t border-earth-border bg-white flex justify-end">
              <button
                onClick={() => setPreviewDoc(null)}
                className="px-4 py-2 bg-gray-200 hover:bg-gray-300 text-gray-800 text-xs font-bold rounded-xl"
              >
                Close Preview
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
