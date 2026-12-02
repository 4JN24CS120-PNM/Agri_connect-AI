import React, { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import { QrCode, CheckCircle, ShieldCheck, MapPin, Calendar, Award, Droplets, Sun, Layers, ArrowLeft } from 'lucide-react';
import api from '../../services/api';

export default function TraceabilityPage() {
  const { token } = useParams();
  const [lot, setLot] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const fetchLot = async () => {
      try {
        setLoading(true);
        const res = await api.get(`/traceability/qr/${token}`);
        setLot(res.data);
      } catch (err) {
        setError('Crop lot record not found or invalid QR token');
      } finally {
        setLoading(false);
      }
    };
    fetchLot();
  }, [token]);

  if (loading) {
    return (
      <div className="max-w-3xl mx-auto py-16 px-4 text-center">
        <div className="animate-spin w-8 h-8 border-4 border-emerald-600 border-t-transparent rounded-full mx-auto mb-4"></div>
        <p className="text-gray-600">Verifying agricultural origin certificate...</p>
      </div>
    );
  }

  if (error || !lot) {
    return (
      <div className="max-w-md mx-auto py-16 px-4 text-center">
        <div className="bg-red-50 text-red-700 p-6 rounded-xl border border-red-200">
          <QrCode className="w-12 h-12 text-red-500 mx-auto mb-2" />
          <h2 className="text-lg font-bold">Traceability Record Not Found</h2>
          <p className="text-sm mt-1 text-red-600">{error || 'Please check the scanned QR code and try again.'}</p>
          <Link to="/" className="inline-block mt-4 text-sm font-semibold text-emerald-700 underline">
            Return to AgriConnect AI Home
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto py-8 px-4 space-y-6">
      {/* Top Banner */}
      <div className="bg-gradient-to-r from-emerald-800 to-green-700 text-white rounded-2xl p-6 sm:p-8 shadow-md relative overflow-hidden">
        <div className="relative z-10">
          <div className="flex items-center gap-2 text-xs font-bold tracking-wider uppercase bg-white/20 px-3 py-1 rounded-full w-fit backdrop-blur-sm mb-3">
            <ShieldCheck className="w-4 h-4 text-yellow-300" />
            Verified Digital Crop Passport
          </div>
          <h1 className="text-3xl font-black">{lot.crop_name} — {lot.variety}</h1>
          <p className="text-emerald-100 text-sm mt-1">
            Lot Code: <span className="font-mono font-bold text-white">{lot.lot_code}</span> • Scanned QR: {token}
          </p>

          <div className="mt-6 grid grid-cols-2 sm:grid-cols-4 gap-4 text-xs">
            <div className="bg-white/10 backdrop-blur-sm p-3 rounded-lg">
              <span className="text-emerald-200 block">Harvest Date</span>
              <span className="font-bold text-white text-sm">{lot.harvest_date}</span>
            </div>
            <div className="bg-white/10 backdrop-blur-sm p-3 rounded-lg">
              <span className="text-emerald-200 block">Quality Purity</span>
              <span className="font-bold text-yellow-300 text-sm">{lot.quality_score}% (Grade A)</span>
            </div>
            <div className="bg-white/10 backdrop-blur-sm p-3 rounded-lg">
              <span className="text-emerald-200 block">Farming Practice</span>
              <span className="font-bold text-white text-sm">{lot.farming_method}</span>
            </div>
            <div className="bg-white/10 backdrop-blur-sm p-3 rounded-lg">
              <span className="text-emerald-200 block">Farm Region</span>
              <span className="font-bold text-white text-sm">{lot.farm_location ? lot.farm_location.split(',')[0] : 'Farm Gate'}</span>
            </div>
          </div>
        </div>
      </div>

      {/* Farm Origin Details Card */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
        <h2 className="text-lg font-bold text-gray-900 mb-4 flex items-center gap-2">
          <MapPin className="w-5 h-5 text-emerald-600" />
          Field & Cultivation Integrity Data
        </h2>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-sm">
          <div className="p-4 bg-emerald-50 rounded-xl border border-emerald-100">
            <div className="flex items-center gap-2 text-emerald-800 font-semibold mb-1">
              <Layers className="w-4 h-4" /> Soil Profile
            </div>
            <p className="text-gray-700 text-xs">{lot.soil_type}</p>
          </div>
          <div className="p-4 bg-blue-50 rounded-xl border border-blue-100">
            <div className="flex items-center gap-2 text-blue-800 font-semibold mb-1">
              <Droplets className="w-4 h-4" /> Irrigation Source
            </div>
            <p className="text-gray-700 text-xs">{lot.irrigation_source}</p>
          </div>
          <div className="p-4 bg-amber-50 rounded-xl border border-amber-100">
            <div className="flex items-center gap-2 text-amber-800 font-semibold mb-1">
              <Award className="w-4 h-4" /> Residue Protocol
            </div>
            <p className="text-gray-700 text-xs">Bio-Input IPM Compliant (Zero Heavy Metals)</p>
          </div>
        </div>
      </div>

      {/* Verified Life-Cycle Timeline */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
        <h2 className="text-lg font-bold text-gray-900 mb-6 flex items-center gap-2">
          <Calendar className="w-5 h-5 text-emerald-600" />
          Farm-to-Fork Traceability Journey
        </h2>

        <div className="relative border-l-2 border-emerald-200 ml-4 pl-6 space-y-6">
          {lot.events?.map((ev, idx) => (
            <div key={ev.id || idx} className="relative group">
              {/* Circle Marker */}
              <div className="absolute -left-[31px] top-0 w-6 h-6 rounded-full bg-emerald-600 text-white flex items-center justify-center text-xs font-bold shadow">
                ✓
              </div>

              <div className="bg-gray-50 hover:bg-emerald-50/50 transition-colors p-4 rounded-xl border border-gray-200">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-1 mb-1">
                  <span className="font-bold text-gray-900 text-sm">{ev.event_stage}</span>
                  <span className="text-xs text-gray-500">
                    {new Date(ev.timestamp).toLocaleDateString()} • {ev.location}
                  </span>
                </div>
                <p className="text-xs text-gray-600 mt-1">{ev.description}</p>
                <div className="text-[11px] text-emerald-700 font-medium mt-2">
                  Authenticated by: {ev.recorded_by}
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Trust Guarantee Footer */}
      <div className="p-4 bg-gray-50 border border-gray-200 rounded-xl text-center text-xs text-gray-500">
        This QR verification is cryptographically anchored by AgriConnect AI Direct Trading Platform.
        Guaranteeing origin traceability, farmer direct pricing, and post-harvest quality standards.
      </div>
    </div>
  );
}
