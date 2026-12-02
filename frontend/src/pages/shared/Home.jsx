import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { useLanguage } from '../../i18n';
import { listingService } from '../../services/listingService';
import {
  Sprout,
  Gavel,
  TrendingUp,
  ShieldCheck,
  Award,
  Wallet,
  Bot,
  Wrench,
  ArrowRight,
  CheckCircle2,
  Users,
  Sparkles,
  HeartHandshake
} from 'lucide-react';

const Home = () => {
  const { isAuthenticated, user } = useAuth();
  const { t } = useLanguage();
  const [featuredListing, setFeaturedListing] = useState(null);
  const [loadingListings, setLoadingListings] = useState(true);

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const data = await listingService.getListings({ status_filter: 'OPEN', limit: 1 });
        if (active && Array.isArray(data) && data.length > 0) {
          setFeaturedListing(data[0]);
        }
      } catch {
        // Leave empty when backend has no listings or is unreachable
      } finally {
        if (active) setLoadingListings(false);
      }
    })();
    return () => {
      active = false;
    };
  }, []);

  const dashboardRoute =
    user?.role === 'FARMER'
      ? '/farmer/dashboard'
      : user?.role === 'BUYER'
      ? '/buyer/dashboard'
      : user?.role === 'TRANSPORT'
      ? '/transport/dashboard'
      : user?.role === 'STORAGE'
      ? '/storage/dashboard'
      : user?.role === 'EQUIPMENT_OWNER'
      ? '/equipment/owner'
      : user?.role === 'ADMIN'
      ? '/admin/dashboard'
      : '/';

  return (
    <div className="space-y-12 pb-12">
      {/* Hero Section */}
      <div className="relative rounded-3xl bg-gradient-to-br from-forest via-forest to-forest-light text-white p-8 sm:p-14 shadow-2xl overflow-hidden border border-forest-light">
        <div className="absolute -right-20 -bottom-20 w-96 h-96 bg-leaf/20 rounded-full blur-3xl pointer-events-none"></div>
        <div className="absolute right-10 top-10 opacity-10 pointer-events-none hidden lg:block">
          <Sprout className="w-80 h-80" />
        </div>

        <div className="max-w-2xl relative z-10 space-y-6">
          <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-forest-900/80 border border-harvest/40 text-harvest text-xs font-bold shadow-sm">
            <Sparkles className="w-4 h-4 text-harvest" />
            Empowering 140+ Million Indian Farmers
          </div>

          <h1 className="text-3xl sm:text-5xl font-black tracking-tight leading-tight">
            Fair Direct Prices.{' '}
            <span className="text-harvest block mt-1">Zero Middlemen.</span>
          </h1>

          <p className="text-sm sm:text-base text-gray-200 leading-relaxed">
            AgriConnect AI connects agricultural producers directly with verified wholesale buyers through real-time competitive live bidding, Agmarknet price intelligence, and multilingual voice assistance.
          </p>

          <div className="flex flex-wrap items-center gap-3 pt-2">
            {isAuthenticated ? (
              <Link
                to={dashboardRoute}
                className="px-6 py-3 rounded-xl bg-harvest text-forest font-black text-sm hover:bg-harvest-light shadow-lg transition-all flex items-center gap-2 transform hover:scale-105"
              >
                Go to My Dashboard
                <ArrowRight className="w-4 h-4" />
              </Link>
            ) : (
              <>
                <Link
                  to="/register"
                  className="px-6 py-3 rounded-xl bg-harvest text-forest font-black text-sm hover:bg-harvest-light shadow-lg transition-all flex items-center gap-2 transform hover:scale-105"
                >
                  Register Free (ರೈತರು / किसान)
                  <ArrowRight className="w-4 h-4" />
                </Link>
                <Link
                  to="/login"
                  className="px-6 py-3 rounded-xl bg-forest-900 border border-leaf-light/40 text-white font-bold text-sm hover:bg-forest-light transition-all"
                >
                  Sign In
                </Link>
              </>
            )}
            <Link
              to="/buyer/marketplace"
              className="px-5 py-3 rounded-xl bg-white/10 text-white font-semibold text-sm hover:bg-white/20 backdrop-blur-xs transition-all"
            >
              Browse Open Auctions
            </Link>
          </div>

          {/* Trust Badges */}
          <div className="flex flex-wrap gap-6 pt-4 border-t border-forest-light/60 text-xs text-gray-200">
            <div className="flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 text-leaf" />
              <span>100% Free for Farmers</span>
            </div>
            <div className="flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 text-leaf" />
              <span>Agmarknet & data.gov.in Official Data</span>
            </div>
            <div className="flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 text-leaf" />
              <span>Socket.IO Live Bidding Engine</span>
            </div>
          </div>
        </div>
      </div>

      {/* Live Marketplace Auction Highlight (Backed Strictly by Real Database Listings) */}
      <div className="bg-white rounded-2xl p-6 border-2 border-forest shadow-md">
        {loadingListings ? (
          <div className="text-xs text-gray-500">Checking live crop auctions...</div>
        ) : featuredListing ? (
          <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
            <div className="space-y-1">
              <span className="text-[10px] font-black uppercase tracking-wider text-harvest-dark px-2 py-0.5 rounded bg-yellow-50 border border-yellow-200">
                Active Live Auction
              </span>
              <h3 className="text-base font-bold text-gray-900">
                {featuredListing.crop_name} ({featuredListing.quantity} {featuredListing.unit}) — {featuredListing.location}
              </h3>
              <p className="text-xs text-gray-600">
                Expected: ₹{Number(featuredListing.expected_price).toLocaleString()}/{featuredListing.unit} • Floor: ₹{Number(featuredListing.minimum_price).toLocaleString()}/{featuredListing.unit} • {featuredListing.total_bids_count} Bid(s)
                {featuredListing.current_highest_bid > 0
                  ? ` (Highest: ₹${Number(featuredListing.current_highest_bid).toLocaleString()}/${featuredListing.unit})`
                  : ''}
              </p>
            </div>
            <Link
              to={`/buyer/listings/${featuredListing.id}`}
              className="px-5 py-2.5 rounded-xl bg-forest text-white font-bold text-xs hover:bg-forest-light shadow transition-all flex items-center gap-1.5 flex-shrink-0"
            >
              <Gavel className="w-4 h-4 text-harvest" />
              Open Real-Time Bidding Room
            </Link>
          </div>
        ) : (
          <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
            <div className="space-y-1">
              <span className="text-[10px] font-black uppercase tracking-wider text-forest px-2 py-0.5 rounded bg-forest-50 border border-forest/20">
                Live Produce Auctions
              </span>
              <h3 className="text-base font-bold text-gray-900">
                No active crop listings posted yet
              </h3>
              <p className="text-xs text-gray-600">
                Registered farmers can publish fresh harvest lots to start receiving real-time competitive bids from verified buyers.
              </p>
            </div>
            <Link
              to="/buyer/marketplace"
              className="px-5 py-2.5 rounded-xl bg-forest text-white font-bold text-xs hover:bg-forest-light shadow transition-all flex items-center gap-1.5 flex-shrink-0"
            >
              <Gavel className="w-4 h-4 text-harvest" />
              Browse Marketplace
            </Link>
          </div>
        )}
      </div>

      {/* Feature Modules Grid */}
      <div className="space-y-4">
        <div className="text-center max-w-xl mx-auto space-y-1">
          <h2 className="text-xl font-bold text-gray-900">Comprehensive Agricultural Trading Ecosystem</h2>
          <p className="text-xs text-gray-500">Built to resolve agricultural market inefficiencies end-to-end</p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6 pt-2">
          {/* 1. Real-time Bidding */}
          <div className="bg-white p-6 rounded-2xl border border-earth-border shadow-sm space-y-3 hover:border-forest transition-colors">
            <div className="w-10 h-10 rounded-xl bg-forest-50 text-forest flex items-center justify-center">
              <Gavel className="w-5 h-5 stroke-[2.5]" />
            </div>
            <h3 className="text-sm font-bold text-gray-900">Real-Time Competitive Bidding</h3>
            <p className="text-xs text-gray-600 leading-relaxed">
              Buyers submit live competitive offers broadcast through Socket.IO rooms. Farmers review bids side-by-side and accept the highest suitable bid with instant receipt generation.
            </p>
            <Link to="/buyer/marketplace" className="text-xs font-bold text-forest hover:underline inline-flex items-center gap-1">
              Explore Auctions →
            </Link>
          </div>

          {/* 2. Mandi Price Intelligence */}
          <div className="bg-white p-6 rounded-2xl border border-earth-border shadow-sm space-y-3 hover:border-forest transition-colors">
            <div className="w-10 h-10 rounded-xl bg-leaf/20 text-forest flex items-center justify-center">
              <TrendingUp className="w-5 h-5 stroke-[2.5]" />
            </div>
            <h3 className="text-sm font-bold text-gray-900">Mandi Price Intelligence</h3>
            <p className="text-xs text-gray-600 leading-relaxed">
              Official Agmarknet and data.gov.in daily modal rates across APMCs. The AI recommendation engine calculates true net farmer income after deducting transit and handling costs.
            </p>
            <Link to="/farmer/market-intelligence" className="text-xs font-bold text-forest hover:underline inline-flex items-center gap-1">
              Check Mandi Rates →
            </Link>
          </div>

          {/* 3. AI Multilingual Voice Assistant */}
          <div className="bg-white p-6 rounded-2xl border border-earth-border shadow-sm space-y-3 hover:border-forest transition-colors">
            <div className="w-10 h-10 rounded-xl bg-yellow-50 text-harvest-dark flex items-center justify-center">
              <Bot className="w-5 h-5 stroke-[2.5]" />
            </div>
            <h3 className="text-sm font-bold text-gray-900">Agri AI Voice Assistant</h3>
            <p className="text-xs text-gray-600 leading-relaxed">
              Speaks Kannada, Hindi, and English with browser Web Speech recognition (STT) and voice readout (TTS). Answers queries with zero hallucination using actual database context.
            </p>
            <Link to="/assistant" className="text-xs font-bold text-forest hover:underline inline-flex items-center gap-1">
              Talk to Assistant →
            </Link>
          </div>

          {/* 4. Farmer Loyalty Rewards */}
          <div className="bg-white p-6 rounded-2xl border border-earth-border shadow-sm space-y-3 hover:border-forest transition-colors">
            <div className="w-10 h-10 rounded-xl bg-emerald-50 text-emerald-700 flex items-center justify-center">
              <Award className="w-5 h-5 stroke-[2.5]" />
            </div>
            <h3 className="text-sm font-bold text-gray-900">Farmer Loyalty Rewards</h3>
            <p className="text-xs text-gray-600 leading-relaxed">
              Earn credits for profile completion (+50 pts), publishing listings (+20 pts) and completing direct buyer sales (+100 pts). Redeem for discounts on tools and certified seeds.
            </p>
            <Link to="/farmer/rewards" className="text-xs font-bold text-forest hover:underline inline-flex items-center gap-1">
              View Reward Rules →
            </Link>
          </div>

          {/* 5. Buyer Escrow & Cashfree Settlement */}
          <div className="bg-white p-6 rounded-2xl border border-earth-border shadow-sm space-y-3 hover:border-forest transition-colors">
            <div className="w-10 h-10 rounded-xl bg-blue-50 text-blue-700 flex items-center justify-center">
              <Wallet className="w-5 h-5 stroke-[2.5]" />
            </div>
            <h3 className="text-sm font-bold text-gray-900">Buyer Escrow & Settlement</h3>
            <p className="text-xs text-gray-600 leading-relaxed">
              Cashfree payment checkout and verified escrow settlement, ensuring guaranteed farmer payouts upon trade confirmation and downloadable PDF receipts.
            </p>
            <Link to="/buyer/dashboard" className="text-xs font-bold text-forest hover:underline inline-flex items-center gap-1">
              Go to Buyer Portal →
            </Link>
          </div>

          {/* 6. Agricultural Equipment Marketplace */}
          <div className="bg-white p-6 rounded-2xl border border-earth-border shadow-sm space-y-3 hover:border-forest transition-colors">
            <div className="w-10 h-10 rounded-xl bg-purple-50 text-purple-700 flex items-center justify-center">
              <Wrench className="w-5 h-5 stroke-[2.5]" />
            </div>
            <h3 className="text-sm font-bold text-gray-900">Equipment & Supplies Store</h3>
            <p className="text-xs text-gray-600 leading-relaxed">
              High-yield hybrid seeds, solar drip irrigation, organic fertilizers and machinery with manufacturer subsidies and loyalty point redemption at checkout.
            </p>
            <Link to="/equipment" className="text-xs font-bold text-forest hover:underline inline-flex items-center gap-1">
              Shop Supplies →
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Home;
