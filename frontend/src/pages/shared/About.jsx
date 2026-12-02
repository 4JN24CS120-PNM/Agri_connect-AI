import React from 'react';
import { Sprout, ShieldCheck, HeartHandshake, Database, Gavel, Award } from 'lucide-react';
import { useLanguage } from '../../i18n';

const About = () => {
  const { t } = useLanguage();

  return (
    <div className="max-w-4xl mx-auto space-y-8 py-4">
      {/* Header */}
      <div className="bg-forest text-white p-8 rounded-3xl shadow-lg relative overflow-hidden">
        <div className="max-w-2xl relative z-10 space-y-3">
          <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-forest-900 text-harvest text-xs font-bold">
            <HeartHandshake className="w-4 h-4" />
            Farmer First Marketplace Architecture
          </div>
          <h1 className="text-3xl font-black">About AgriConnect AI</h1>
          <p className="text-xs sm:text-sm text-gray-200 leading-relaxed">
            An intelligent farmer-to-market direct trading and bidding platform engineered to eliminate intermediary commissions, deliver price transparency, and empower agricultural communities across India.
          </p>
        </div>
      </div>

      {/* Core Principles */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 text-xs">
        <div className="bg-white p-6 rounded-2xl border border-earth-border shadow-sm space-y-2">
          <div className="w-10 h-10 rounded-xl bg-forest-50 text-forest flex items-center justify-center font-bold">
            <Gavel className="w-5 h-5" />
          </div>
          <h3 className="text-sm font-bold text-gray-900">Direct Competitive Bidding</h3>
          <p className="text-gray-600 leading-relaxed">
            Eliminates multi-tiered middlemen by connecting farmers directly with institutional buyers, retail chains and processors via real-time Socket.IO auctions.
          </p>
        </div>

        <div className="bg-white p-6 rounded-2xl border border-earth-border shadow-sm space-y-2">
          <div className="w-10 h-10 rounded-xl bg-leaf/20 text-forest flex items-center justify-center font-bold">
            <Database className="w-5 h-5" />
          </div>
          <h3 className="text-sm font-bold text-gray-900">Official Agmarknet Mandi Rates</h3>
          <p className="text-gray-600 leading-relaxed">
            Integrates verified daily modal and price trends from Agmarknet & data.gov.in portals to ensure farmers never sell below prevailing APMC averages.
          </p>
        </div>

        <div className="bg-white p-6 rounded-2xl border border-earth-border shadow-sm space-y-2">
          <div className="w-10 h-10 rounded-xl bg-yellow-50 text-harvest-dark flex items-center justify-center font-bold">
            <Award className="w-5 h-5" />
          </div>
          <h3 className="text-sm font-bold text-gray-900">Loyalty Rewards for Inputs</h3>
          <p className="text-gray-600 leading-relaxed">
            Platform loyalty credits reward farmers for active participation and trade agreements, redeemable directly for high-yield seeds and irrigation tools.
          </p>
        </div>
      </div>

      {/* Platform Architecture Notice */}
      <div className="p-6 bg-white rounded-2xl border border-earth-border shadow-sm space-y-2 text-xs">
        <h3 className="text-sm font-bold text-gray-900 flex items-center gap-2">
          <ShieldCheck className="w-4 h-4 text-forest" />
          Platform Architecture & Transparency
        </h3>
        <p className="text-gray-600 leading-relaxed">
          AgriConnect AI is built with a FastAPI backend, SQLAlchemy ORM with PostgreSQL/SQLite support, Socket.IO rooms for real-time live bidding, browser-native Web Speech STT/TTS abstractions, Cashfree payment gateway integration, and a full multilingual translation layer.
        </p>
      </div>
    </div>
  );
};

export default About;
