import React from 'react';
import { Sprout, ShieldCheck, HeartHandshake, Database } from 'lucide-react';

const Footer = () => {
  return (
    <footer className="bg-forest-900 text-gray-300 text-xs border-t border-forest-light mt-auto">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
          <div className="space-y-2">
            <div className="flex items-center space-x-2 text-white font-bold text-base">
              <Sprout className="w-5 h-5 text-leaf" />
              <span>AgriConnect AI</span>
            </div>
            <p className="text-gray-400 text-[11px] leading-relaxed">
              Empowering farmers across India with direct market access, real-time live competitive bidding, AI market intelligence and loyalty rewards.
            </p>
            <div className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-forest-800 text-harvest text-[10px] font-bold">
              <HeartHandshake className="w-3.5 h-3.5" />
              100% Free Registration for Farmers
            </div>
          </div>

          <div>
            <h5 className="text-white font-bold mb-2.5">Platform Modules</h5>
            <ul className="space-y-1.5 text-gray-400 text-[11px]">
              <li>Real-Time Socket.IO Bidding</li>
              <li>Agmarknet Price Intelligence</li>
              <li>AI Multilingual Voice Assistant</li>
              <li>Farmer Loyalty Points Ledger</li>
              <li>Prepaid Buyer Wallet & Escrow</li>
            </ul>
          </div>

          <div>
            <h5 className="text-white font-bold mb-2.5">Official Data Sources</h5>
            <div className="flex items-start gap-2 text-gray-400 text-[11px]">
              <Database className="w-4 h-4 text-leaf flex-shrink-0 mt-0.5" />
              <p className="leading-relaxed">
                Market price datasets curated from official <span className="text-white font-semibold">Agmarknet</span> & <span className="text-white font-semibold">data.gov.in</span> portals with real-time freshness tracking.
              </p>
            </div>
          </div>

          <div>
            <h5 className="text-white font-bold mb-2.5">Platform Notice</h5>
            <p className="text-gray-400 text-[11px] leading-relaxed">
              Direct farmer-to-market trading platform with real-time bidding, verified document onboarding, and Cashfree payment settlement.
            </p>
            <div className="mt-2 text-[10px] text-gray-400">
              © 2026 AgriConnect AI. Built for national agricultural innovation.
            </div>
          </div>
        </div>
      </div>
    </footer>
  );
};

export default Footer;
