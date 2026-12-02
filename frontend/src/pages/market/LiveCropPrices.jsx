import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import {
  Search,
  RefreshCw,
  Globe,
  AlertTriangle,
  WifiOff,
  CheckCircle2,
  XCircle,
  Clock,
  MapPin,
  Filter,
  Bot,
  TrendingUp,
  Info,
  Loader2,
  Database,
} from 'lucide-react';
import {
  BarChart,
  Bar,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from 'recharts';
import { liveMarketService } from '../../services/liveMarketService';
import { useLanguage } from '../../i18n';

// Commodity labels strictly used as clickable search query shortcuts (zero hardcoded price numbers).
const SEARCH_SHORTCUTS = [
  'Tomato',
  'Onion',
  'Potato',
  'Mango',
  'Banana',
  'Wheat',
  'Paddy',
  'Maize',
  'Groundnut',
  'Mustard',
];

const formatPrice = (val, unit = 'Quintal') => {
  if (val === null || val === undefined || Number.isNaN(Number(val))) {
    return 'Not reported';
  }
  return `₹${Number(val).toLocaleString('en-IN', { maximumFractionDigits: 2 })} / ${unit}`;
};

const formatDateTime = (iso) => {
  if (!iso) return 'Not yet retrieved';
  try {
    return new Date(iso).toLocaleString('en-IN', {
      dateStyle: 'medium',
      timeStyle: 'short',
    });
  } catch {
    return String(iso);
  }
};

const LiveCropPrices = () => {
  const { currentLang } = useLanguage();
  const [searchParams, setSearchParams] = useSearchParams();

  const [cropInput, setCropInput] = useState(searchParams.get('crop') || '');
  const [selectedState, setSelectedState] = useState('');
  const [selectedDistrict, setSelectedDistrict] = useState('');
  const [selectedMarket, setSelectedMarket] = useState('');
  const [selectedVariety, setSelectedVariety] = useState('');

  const [sources, setSources] = useState([]);
  const [sourcesLoading, setSourcesLoading] = useState(true);
  const [refreshingSources, setRefreshingSources] = useState(false);

  const [searchResult, setSearchResult] = useState(null);
  const [searching, setSearching] = useState(false);
  const [requestError, setRequestError] = useState(null);

  const [aiQuestion, setAiQuestion] = useState('');
  const [aiLoading, setAiLoading] = useState(false);
  const [aiResponse, setAiResponse] = useState(null);

  const loadSourcesStatus = async (checkLive = true) => {
    setSourcesLoading(true);
    try {
      const data = await liveMarketService.getSources(checkLive);
      setSources(Array.isArray(data) ? data : []);
    } catch {
      setSources([]);
    } finally {
      setSourcesLoading(false);
    }
  };

  useEffect(() => {
    const initialCrop = (searchParams.get('crop') || '').trim();
    if (initialCrop) {
      runSearch({ crop: initialCrop });
    } else {
      loadSourcesStatus(true);
    }
  }, []);

  const runSearch = async ({
    crop = cropInput,
    state = selectedState,
    district = selectedDistrict,
    market = selectedMarket,
    variety = selectedVariety,
    forceRefresh = false,
  } = {}) => {
    const trimmed = (crop || '').trim();
    if (!trimmed) {
      setSearchResult({
        status: 'INVALID_QUERY',
        message: 'Please enter a crop or agricultural commodity name to search.',
        records: [],
        market_comparison: [],
        price_history: [],
        has_price_history: false,
        retained_history_records: [],
        filter_options: { states: [], districts: [], markets: [], varieties: [] },
        sources,
      });
      return;
    }

    setSearching(true);
    setRequestError(null);
    setSearchParams({ crop: trimmed });

    try {
      const data = await liveMarketService.searchLivePrices({
        crop: trimmed,
        state: state || undefined,
        district: district || undefined,
        market: market || undefined,
        variety: variety || undefined,
        forceRefresh,
      });
      setSearchResult(data);
      if (Array.isArray(data.sources) && data.sources.length > 0) {
        setSources(data.sources);
      }
      setSourcesLoading(false);
    } catch {
      setRequestError('Unable to retrieve current market data. Please try again.');
      setSearchResult(null);
    } finally {
      setSearching(false);
    }
  };

  const handleSubmitSearch = (e) => {
    e.preventDefault();
    setSelectedState('');
    setSelectedDistrict('');
    setSelectedMarket('');
    setSelectedVariety('');
    setAiResponse(null);
    runSearch({
      crop: cropInput,
      state: '',
      district: '',
      market: '',
      variety: '',
    });
  };

  const handleQuickCropClick = (cropName) => {
    setCropInput(cropName);
    setSelectedState('');
    setSelectedDistrict('');
    setSelectedMarket('');
    setSelectedVariety('');
    setAiResponse(null);
    runSearch({
      crop: cropName,
      state: '',
      district: '',
      market: '',
      variety: '',
    });
  };

  const handleFilterChange = (field, value) => {
    let nextState = selectedState;
    let nextDistrict = selectedDistrict;
    let nextMarket = selectedMarket;
    let nextVariety = selectedVariety;

    if (field === 'state') {
      nextState = value;
      nextDistrict = '';
      nextMarket = '';
      setSelectedState(value);
      setSelectedDistrict('');
      setSelectedMarket('');
    } else if (field === 'district') {
      nextDistrict = value;
      nextMarket = '';
      setSelectedDistrict(value);
      setSelectedMarket('');
    } else if (field === 'market') {
      nextMarket = value;
      setSelectedMarket(value);
    } else if (field === 'variety') {
      nextVariety = value;
      setSelectedVariety(value);
    }

    if (cropInput.trim()) {
      runSearch({
        crop: cropInput,
        state: nextState,
        district: nextDistrict,
        market: nextMarket,
        variety: nextVariety,
      });
    }
  };

  const handleRefreshOnlineSources = async () => {
    setRefreshingSources(true);
    try {
      if (cropInput.trim()) {
        await runSearch({ forceRefresh: true });
      } else {
        const data = await liveMarketService.refreshSources();
        setSources(Array.isArray(data) ? data : []);
      }
    } finally {
      setRefreshingSources(false);
    }
  };

  const handleAskOllama = async (e) => {
    e.preventDefault();
    const q = aiQuestion.trim();
    if (!q && !cropInput.trim()) return;

    setAiLoading(true);
    try {
      const data = await liveMarketService.aiExplainLivePrices({
        question: q || `Explain verified online prices for ${cropInput.trim()}`,
        cropName: q ? undefined : cropInput.trim() || undefined,
        state: selectedState || undefined,
        district: selectedDistrict || undefined,
        market: selectedMarket || undefined,
        language: currentLang || 'en',
      });
      setAiResponse(data);
      if (data.search_result) {
        setSearchResult(data.search_result);
        if (data.parsed_query?.crop_name) {
          setCropInput(data.parsed_query.crop_name);
        }
        if (Array.isArray(data.search_result.sources)) {
          setSources(data.search_result.sources);
        }
      }
    } catch {
      setAiResponse({
        ollama_available: false,
        explanation:
          'Could not reach the backend AI endpoint right now. Normal crop-price search above remains available independently.',
      });
    } finally {
      setAiLoading(false);
    }
  };

  const summary = searchResult?.summary;
  const records = searchResult?.records || [];
  const marketComparison = searchResult?.market_comparison || [];
  const priceHistory = searchResult?.price_history || [];
  const hasPriceHistory = Boolean(searchResult?.has_price_history && priceHistory.length >= 2);
  const filterOptions = searchResult?.filter_options || {
    states: [],
    districts: [],
    markets: [],
    varieties: [],
  };
  const retainedHistory = searchResult?.retained_history_records || [];

  // Build bar chart rows strictly from real marketComparison items that have numeric prices
  const comparisonChartData = marketComparison
    .filter((item) => item.modal_price != null)
    .slice(0, 12)
    .map((item) => ({
      mandi:
        item.market_name.length > 18
          ? `${item.market_name.slice(0, 16)}…`
          : item.market_name,
      fullMandi: `${item.market_name} (${item.district}, ${item.state})`,
      min: item.min_price ?? undefined,
      modal: item.modal_price,
      max: item.max_price ?? undefined,
    }));

  return (
    <div className="space-y-6">
      {/* Header Banner */}
      <div className="bg-gradient-to-r from-forest-dark via-forest to-emerald-800 text-white p-6 md:p-8 rounded-2xl shadow-md">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/15 text-xs font-semibold uppercase tracking-wide mb-3">
              <Globe className="w-3.5 h-3.5 text-leaf-light" />
              Verified Live Online Market Data • Zero Demo Prices
            </div>
            <h1 className="text-2xl md:text-3xl font-extrabold tracking-tight">
              Live Online Crop Prices
            </h1>
            <p className="text-gray-200 text-sm mt-1 max-w-2xl">
              Search real commodity & mandi records fetched directly from official public AGMARKNET
              and Government Open Data (OGD India) resources, with exact reporting dates and zero
              simulated data.
            </p>
          </div>
          <button
            type="button"
            onClick={handleRefreshOnlineSources}
            disabled={refreshingSources || searching}
            className="inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-white text-forest-dark font-bold text-sm hover:bg-cream transition shadow-sm disabled:opacity-60"
          >
            <RefreshCw className={`w-4 h-4 ${refreshingSources ? 'animate-spin' : ''}`} />
            {refreshingSources ? 'Checking Online Sources…' : 'Refresh Online Sources'}
          </button>
        </div>

        {/* Honest Source Connection Status Strip */}
        <div className="mt-5 pt-5 border-t border-white/15">
          <div className="flex items-center justify-between text-xs text-gray-200 mb-2.5">
            <span className="font-semibold uppercase tracking-wider flex items-center gap-1.5">
              <Database className="w-3.5 h-3.5 text-leaf-light" />
              Configured Online Data Sources
            </span>
            {searchResult?.last_retrieval_at && (
              <span className="inline-flex items-center gap-1 text-gray-100">
                <Clock className="w-3.5 h-3.5" />
                Last retrieval: {formatDateTime(searchResult.last_retrieval_at)}
              </span>
            )}
          </div>

          {sourcesLoading && sources.length === 0 ? (
            <div className="text-xs text-gray-200 flex items-center gap-2">
              <Loader2 className="w-3.5 h-3.5 animate-spin" /> Checking real upstream connectivity…
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
              {sources.map((src) => (
                <div
                  key={src.source_key}
                  className={`rounded-xl p-3 border text-xs ${
                    src.connected
                      ? 'bg-emerald-950/45 border-emerald-400/35'
                      : 'bg-red-950/35 border-amber-300/35'
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <span className="font-bold text-white leading-snug">{src.source_name}</span>
                    {src.connected ? (
                      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-emerald-500/25 text-emerald-200 font-bold shrink-0">
                        <CheckCircle2 className="w-3 h-3" /> Connected
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-amber-500/25 text-amber-200 font-bold shrink-0">
                        <XCircle className="w-3 h-3" /> Unavailable
                      </span>
                    )}
                  </div>
                  <p className="text-gray-300 mt-1">{src.access_method}</p>
                  {src.connected ? (
                    <p className="text-emerald-200 mt-1">
                      Latest date: <strong>{src.latest_record_date || 'N/A'}</strong> •{' '}
                      {src.records_fetched} validated rows
                    </p>
                  ) : (
                    <p className="text-amber-200 mt-1 line-clamp-2">
                      {src.error_message || 'Automated feed unavailable'}
                    </p>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Live Search & Cascading Location Filters */}
      <div className="card space-y-4">
        <form onSubmit={handleSubmitSearch} className="flex flex-col md:flex-row gap-3">
          <div className="relative flex-1">
            <Search className="w-5 h-5 text-gray-400 absolute left-3.5 top-3" />
            <input
              type="text"
              value={cropInput}
              onChange={(e) => setCropInput(e.target.value)}
              placeholder="Search commodity (e.g. Tomato, Onion, Potato, Mango, Banana, Wheat)..."
              className="w-full pl-11 pr-4 py-2.5 rounded-xl border border-earth-border focus:outline-none focus:ring-2 focus:ring-forest text-sm font-medium"
            />
          </div>
          <button
            type="submit"
            disabled={searching}
            className="btn-primary px-6 py-2.5 rounded-xl font-bold text-sm flex items-center justify-center gap-2 disabled:opacity-60"
          >
            {searching ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" /> Searching Online…
              </>
            ) : (
              <>
                <Search className="w-4 h-4" /> Fetch Live Prices
              </>
            )}
          </button>
        </form>

        <div className="flex flex-wrap items-center gap-2 text-xs">
          <span className="text-gray-500 font-semibold">Search shortcuts:</span>
          {SEARCH_SHORTCUTS.map((cropName) => (
            <button
              key={cropName}
              type="button"
              onClick={() => handleQuickCropClick(cropName)}
              className={`px-3 py-1 rounded-full border transition font-medium ${
                cropInput.trim().toLowerCase() === cropName.toLowerCase()
                  ? 'bg-forest text-white border-forest'
                  : 'bg-cream text-gray-700 border-earth-border hover:border-forest'
              }`}
            >
              {cropName}
            </button>
          ))}
        </div>

        {/* Dynamic Filters strictly derived from returned online records */}
        {searchResult && searchResult.status !== 'UNAVAILABLE' && (
          <div className="pt-3 border-t border-earth-border grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
            <div>
              <label className="text-xs font-semibold text-gray-600 mb-1 flex items-center gap-1">
                <MapPin className="w-3.5 h-3.5 text-forest" /> State
              </label>
              <select
                value={selectedState}
                onChange={(e) => handleFilterChange('state', e.target.value)}
                className="w-full rounded-lg border border-earth-border px-3 py-2 text-sm bg-white"
              >
                <option value="">All States ({filterOptions.states.length})</option>
                {filterOptions.states.map((st) => (
                  <option key={st} value={st}>
                    {st}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="text-xs font-semibold text-gray-600 mb-1 flex items-center gap-1">
                <Filter className="w-3.5 h-3.5 text-forest" /> District
              </label>
              <select
                value={selectedDistrict}
                onChange={(e) => handleFilterChange('district', e.target.value)}
                className="w-full rounded-lg border border-earth-border px-3 py-2 text-sm bg-white"
              >
                <option value="">All Districts ({filterOptions.districts.length})</option>
                {filterOptions.districts.map((dist) => (
                  <option key={dist} value={dist}>
                    {dist}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="text-xs font-semibold text-gray-600 mb-1 flex items-center gap-1">
                <Filter className="w-3.5 h-3.5 text-forest" /> Market / Mandi
              </label>
              <select
                value={selectedMarket}
                onChange={(e) => handleFilterChange('market', e.target.value)}
                className="w-full rounded-lg border border-earth-border px-3 py-2 text-sm bg-white"
              >
                <option value="">All Markets ({filterOptions.markets.length})</option>
                {filterOptions.markets.map((mkt) => (
                  <option key={mkt} value={mkt}>
                    {mkt}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="text-xs font-semibold text-gray-600 mb-1 flex items-center gap-1">
                <Filter className="w-3.5 h-3.5 text-forest" /> Variety
              </label>
              <select
                value={selectedVariety}
                onChange={(e) => handleFilterChange('variety', e.target.value)}
                className="w-full rounded-lg border border-earth-border px-3 py-2 text-sm bg-white"
              >
                <option value="">All Varieties ({filterOptions.varieties.length})</option>
                {filterOptions.varieties.map((v) => (
                  <option key={v} value={v}>
                    {v}
                  </option>
                ))}
              </select>
            </div>
          </div>
        )}
      </div>

      {/* Independent Ollama Natural-Language Price Assistant */}
      <div className="card bg-emerald-50/50 border-emerald-200 space-y-3">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Bot className="w-5 h-5 text-forest" />
            <h2 className="text-base font-bold text-forest-dark">
              Ask Ollama AI About Retrieved Crop Prices
            </h2>
          </div>
          <span className="text-xs text-gray-600 bg-white px-2.5 py-1 rounded-full border border-emerald-200">
            Reads verified backend records only • Normal search above works independently if Ollama is offline
          </span>
        </div>

        <form onSubmit={handleAskOllama} className="flex flex-col sm:flex-row gap-2.5">
          <input
            type="text"
            value={aiQuestion}
            onChange={(e) => setAiQuestion(e.target.value)}
            placeholder="Ask e.g. 'What is the current Onion price in Maharashtra?' or 'Explain latest Tomato prices'"
            className="flex-1 px-4 py-2 rounded-xl border border-emerald-300 bg-white text-sm focus:outline-none focus:ring-2 focus:ring-forest"
          />
          <button
            type="submit"
            disabled={aiLoading}
            className="px-5 py-2 rounded-xl bg-forest text-white font-semibold text-sm hover:bg-forest-dark transition flex items-center justify-center gap-2 disabled:opacity-60"
          >
            {aiLoading ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" /> Analyzing Retrieved Data…
              </>
            ) : (
              <>
                <Bot className="w-4 h-4" /> Fetch & Explain with Ollama
              </>
            )}
          </button>
        </form>

        {aiResponse && (
          <div className="p-4 rounded-xl bg-white border border-emerald-200 space-y-2">
            <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
              <span className="font-bold text-forest-dark flex items-center gap-1.5">
                <Bot className="w-4 h-4" />
                {aiResponse.ollama_available
                  ? `Ollama Explanation (${aiResponse.model_used || 'local model'})`
                  : 'Ollama Unavailable — Showing Verified Record Summary'}
              </span>
              {aiResponse.parsed_query?.crop_name && (
                <span className="text-gray-500">
                  Detected query: <strong>{aiResponse.parsed_query.crop_name}</strong>
                  {aiResponse.parsed_query.state ? ` • ${aiResponse.parsed_query.state}` : ''}
                </span>
              )}
            </div>
            <p className="text-sm text-gray-800 whitespace-pre-line leading-relaxed">
              {aiResponse.explanation}
            </p>
            <p className="text-[11px] text-gray-500 flex items-center gap-1">
              <Info className="w-3.5 h-3.5" />
              AI narrative summarizes backend-validated source records below and is never treated as a primary price record.
            </p>
          </div>
        )}
      </div>

      {/* Loading State */}
      {searching && (
        <div className="card p-10 text-center space-y-3">
          <Loader2 className="w-10 h-10 text-forest animate-spin mx-auto" />
          <p className="font-semibold text-gray-800">
            Fetching & validating verified records from online market sources…
          </p>
          <p className="text-xs text-gray-500">
            Connecting via AgriConnect backend (strict validation • no demo or estimated data)
          </p>
        </div>
      )}

      {/* Initial Prompt State (no search run yet) */}
      {!searching && !requestError && !searchResult && (
        <div className="card p-10 text-center space-y-2 border-dashed border-2 border-earth-border">
          <Search className="w-10 h-10 text-gray-400 mx-auto" />
          <h3 className="text-lg font-bold text-gray-800">Search a Crop to Retrieve Real Market Data</h3>
          <p className="text-sm text-gray-600 max-w-xl mx-auto">
            Enter a crop name above or click any commodity shortcut (Tomato, Onion, Potato, Mango, Banana, Wheat) to query live AGMARKNET & Government Open Data sources.
          </p>
        </div>
      )}

      {/* Server/Network Unavailable State */}
      {!searching && (requestError || searchResult?.status === 'UNAVAILABLE') && (
        <div className="space-y-4">
          <div className="card bg-red-50 border-red-200 p-6 flex items-start gap-4">
            <WifiOff className="w-7 h-7 text-red-600 shrink-0 mt-0.5" />
            <div>
              <h3 className="text-base font-bold text-red-900">
                {requestError || searchResult?.message || 'Unable to retrieve current market data. Please try again.'}
              </h3>
              <p className="text-sm text-red-700 mt-1">
                Live upstream market servers could not be reached. Per zero-demo policy, no synthetic or estimated prices are shown.
              </p>
            </div>
          </div>

          {retainedHistory.length > 0 && (
            <div className="card space-y-3 border-amber-300 bg-amber-50/40">
              <div className="flex items-center gap-2 text-amber-900 font-bold text-sm">
                <AlertTriangle className="w-4 h-4 text-amber-600" />
                Previously Retrieved Historical Records (Not Current — Online Feed Offline)
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-xs text-left">
                  <thead className="bg-amber-100/70 text-amber-900 uppercase">
                    <tr>
                      <th className="py-2 px-3">Crop</th>
                      <th className="py-2 px-3">Market</th>
                      <th className="py-2 px-3">State</th>
                      <th className="py-2 px-3">Modal (INR/Qtl)</th>
                      <th className="py-2 px-3">Reporting Date</th>
                      <th className="py-2 px-3">Source</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-amber-200">
                    {retainedHistory.slice(0, 20).map((row) => (
                      <tr key={row.record_hash}>
                        <td className="py-2 px-3 font-semibold">{row.crop_name}</td>
                        <td className="py-2 px-3">{row.market_name}</td>
                        <td className="py-2 px-3">{row.state}</td>
                        <td className="py-2 px-3 font-bold">₹{row.modal_price}</td>
                        <td className="py-2 px-3 text-amber-800 font-semibold">{row.reporting_date} (Old)</td>
                        <td className="py-2 px-3">{row.source}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      )}

      {/* No Verified Records Found State */}
      {!searching && !requestError && (searchResult?.status === 'NO_DATA' || searchResult?.status === 'INVALID_QUERY') && (
        <div className="card p-8 text-center space-y-2 border-amber-200 bg-amber-50/40">
          <AlertTriangle className="w-9 h-9 text-amber-600 mx-auto" />
          <h3 className="text-lg font-bold text-gray-900">
            {searchResult.message || 'No verified price records are currently available for this crop.'}
          </h3>
          <p className="text-sm text-gray-600 max-w-lg mx-auto">
            Try clearing state/district filters or searching another agricultural commodity from official public datasets.
          </p>
        </div>
      )}

      {/* Verified Data Display */}
      {!searching && !requestError && summary && records.length > 0 && (
        <div className="space-y-6">
          {/* Stale-Data Warning Banner */}
          {(summary.is_stale || summary.stale_warning) && (
            <div className="card bg-amber-50 border-amber-300 p-4 flex items-start gap-3">
              <AlertTriangle className="w-5 h-5 text-amber-600 shrink-0 mt-0.5" />
              <div className="text-sm text-amber-950">
                <p className="font-bold">Reporting Date & Freshness Notice</p>
                <p className="mt-0.5">{summary.stale_warning}</p>
              </div>
            </div>
          )}

          {/* Price Summary Cards (only verified retrieved metrics) */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {summary.national_weighted_avg != null && (
              <div className="card border-l-4 border-l-emerald-600 bg-emerald-50/30">
                <div className="flex items-center justify-between text-xs text-emerald-800 font-bold uppercase">
                  <span>All-India Weighted Avg</span>
                  <span className="px-2 py-0.5 rounded bg-emerald-100 text-emerald-800">Current</span>
                </div>
                <p className="text-2xl font-extrabold text-forest-dark mt-2">
                  {formatPrice(summary.national_weighted_avg, summary.unit)}
                </p>
                <p className="text-xs text-gray-600 mt-1">
                  Date: <strong>{summary.national_reporting_date}</strong> • Agmarknet Dashboard
                  {summary.msp_price ? ` • MSP: ₹${summary.msp_price}` : ''}
                </p>
              </div>
            )}

            <div className="card border-l-4 border-l-blue-600">
              <div className="flex items-center justify-between text-xs text-gray-500 font-bold uppercase">
                <span>Minimum Price</span>
                {summary.mandi_is_stale && (
                  <span className="px-2 py-0.5 rounded bg-amber-100 text-amber-800">Historical</span>
                )}
              </div>
              <p className="text-2xl font-extrabold text-gray-900 mt-2">
                {formatPrice(summary.min_price, summary.unit)}
              </p>
              <p className="text-xs text-gray-500 mt-1">
                {summary.mandi_reporting_date
                  ? `Mandi reporting date: ${summary.mandi_reporting_date}`
                  : 'Summary feed does not publish min price'}
              </p>
            </div>

            <div className="card border-l-4 border-l-indigo-600">
              <div className="flex items-center justify-between text-xs text-gray-500 font-bold uppercase">
                <span>Maximum Price</span>
                {summary.mandi_is_stale && (
                  <span className="px-2 py-0.5 rounded bg-amber-100 text-amber-800">Historical</span>
                )}
              </div>
              <p className="text-2xl font-extrabold text-gray-900 mt-2">
                {formatPrice(summary.max_price, summary.unit)}
              </p>
              <p className="text-xs text-gray-500 mt-1">
                {summary.mandi_reporting_date
                  ? `Mandi reporting date: ${summary.mandi_reporting_date}`
                  : 'Summary feed does not publish max price'}
              </p>
            </div>

            <div className="card border-l-4 border-l-harvest">
              <div className="flex items-center justify-between text-xs text-gray-500 font-bold uppercase">
                <span>Modal Price (Avg)</span>
                <span className="text-[11px] font-semibold text-gray-600">
                  {summary.currency} / {summary.unit}
                </span>
              </div>
              <p className="text-2xl font-extrabold text-forest mt-2">
                {formatPrice(summary.modal_price_avg, summary.unit)}
              </p>
              <p className="text-xs text-gray-500 mt-1">
                Across {summary.total_records} validated record(s) • Latest:{' '}
                <strong>{summary.latest_reporting_date}</strong>
              </p>
            </div>
          </div>

          {/* Market-Wise Comparison Chart (only when real comparison records exist) */}
          {comparisonChartData.length > 0 && (
            <div className="card">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-4">
                <div>
                  <h2 className="text-lg font-bold text-gray-900 flex items-center gap-2">
                    <TrendingUp className="w-5 h-5 text-forest" />
                    Market-Wise Price Comparison ({summary.crop_query})
                  </h2>
                  <p className="text-xs text-gray-500">
                    Real prices retrieved per market ({summary.currency} per {summary.unit}) •
                    Reporting date: <strong>{summary.mandi_reporting_date || summary.latest_reporting_date}</strong>
                  </p>
                </div>
                {summary.mandi_is_stale && (
                  <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-amber-100 text-amber-800 text-xs font-bold">
                    <AlertTriangle className="w-3.5 h-3.5" /> Historical Mandi Date ({summary.mandi_reporting_date})
                  </span>
                )}
              </div>

              <div className="h-72 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={comparisonChartData} margin={{ top: 10, right: 20, left: 10, bottom: 25 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                    <XAxis dataKey="mandi" tick={{ fontSize: 11 }} angle={-15} textAnchor="end" height={55} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip
                      formatter={(val) => [`₹${val}`, undefined]}
                      labelFormatter={(_, payload) => payload?.[0]?.payload?.fullMandi || ''}
                    />
                    <Legend />
                    {comparisonChartData.some((d) => d.min != null) && (
                      <Bar dataKey="min" name="Min Price (₹/Qtl)" fill="#60a5fa" radius={[3, 3, 0, 0]} />
                    )}
                    <Bar dataKey="modal" name="Modal Price (₹/Qtl)" fill="#15803d" radius={[3, 3, 0, 0]} />
                    {comparisonChartData.some((d) => d.max != null) && (
                      <Bar dataKey="max" name="Max Price (₹/Qtl)" fill="#f59e0b" radius={[3, 3, 0, 0]} />
                    )}
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}

          {/* Genuine Price History Chart (strictly ONLY when >= 2 real reporting dates were retrieved) */}
          {hasPriceHistory ? (
            <div className="card">
              <div className="mb-4">
                <h2 className="text-lg font-bold text-gray-900">
                  Verified Historical Price Series ({summary.crop_query})
                </h2>
                <p className="text-xs text-gray-500">
                  Plotted exclusively from {priceHistory.length} retrieved online reporting snapshots
                  (zero interpolated or synthetic trend points).
                </p>
              </div>
              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={priceHistory} margin={{ top: 10, right: 20, left: 10, bottom: 10 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                    <XAxis dataKey="reporting_date" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip formatter={(val) => [`₹${val}`, undefined]} />
                    <Legend />
                    <Line
                      type="monotone"
                      dataKey="modal_price"
                      name="Modal / Weighted Price (₹/Qtl)"
                      stroke="#15803d"
                      strokeWidth={2.5}
                      dot={{ r: 4 }}
                    />
                    {priceHistory.some((d) => d.min_price != null) && (
                      <Line
                        type="monotone"
                        dataKey="min_price"
                        name="Min Price (₹/Qtl)"
                        stroke="#3b82f6"
                        strokeWidth={1.5}
                        dot={{ r: 3 }}
                      />
                    )}
                    {priceHistory.some((d) => d.max_price != null) && (
                      <Line
                        type="monotone"
                        dataKey="max_price"
                        name="Max Price (₹/Qtl)"
                        stroke="#f59e0b"
                        strokeWidth={1.5}
                        dot={{ r: 3 }}
                      />
                    )}
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
          ) : (
            <div className="card bg-gray-50 border-gray-200 p-4 text-xs text-gray-600 flex items-center gap-2">
              <Info className="w-4 h-4 text-gray-500 shrink-0" />
              Price history chart omitted: at least 2 distinct real reporting dates are required from verified online sources before rendering any historical trend line.
            </div>
          )}

          {/* Full Validated Market Records Table */}
          <div className="card">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-4">
              <div>
                <h2 className="text-lg font-bold text-gray-900">
                  Retrieved Market Price Records ({records.length})
                </h2>
                <p className="text-xs text-gray-500">
                  Showing verified records retrieved online at{' '}
                  <strong>{formatDateTime(searchResult.last_retrieval_at)}</strong>
                </p>
              </div>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-sm text-left">
                <thead className="bg-cream text-gray-700 text-xs uppercase border-b border-earth-border">
                  <tr>
                    <th className="py-3 px-3">Crop & Variety</th>
                    <th className="py-3 px-3">Market / Mandi</th>
                    <th className="py-3 px-3">District & State</th>
                    <th className="py-3 px-3">Min (₹/Qtl)</th>
                    <th className="py-3 px-3">Max (₹/Qtl)</th>
                    <th className="py-3 px-3">Modal (₹/Qtl)</th>
                    <th className="py-3 px-3">Reporting Date</th>
                    <th className="py-3 px-3">Source</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-100">
                  {records.map((rec) => (
                    <tr key={rec.record_hash} className="hover:bg-cream/40">
                      <td className="py-3 px-3">
                        <div className="font-bold text-gray-900">{rec.crop_name}</div>
                        <div className="text-xs text-gray-500">
                          {rec.variety || 'Variety not specified'}
                          {rec.grade ? ` • ${rec.grade}` : ''}
                        </div>
                      </td>
                      <td className="py-3 px-3 font-medium text-gray-800">{rec.market_name}</td>
                      <td className="py-3 px-3 text-xs text-gray-600">
                        <div>{rec.district}</div>
                        <div className="font-semibold text-gray-700">{rec.state}</div>
                      </td>
                      <td className="py-3 px-3 text-gray-700">
                        {rec.min_price != null ? `₹${rec.min_price}` : '—'}
                      </td>
                      <td className="py-3 px-3 text-gray-700">
                        {rec.max_price != null ? `₹${rec.max_price}` : '—'}
                      </td>
                      <td className="py-3 px-3 font-bold text-forest">
                        ₹{rec.modal_price}{' '}
                        <span className="text-[11px] font-normal text-gray-500">
                          ({rec.currency}/{rec.unit})
                        </span>
                      </td>
                      <td className="py-3 px-3 text-xs">
                        <div className="font-semibold text-gray-800">{rec.reporting_date}</div>
                        {rec.is_stale ? (
                          <span className="inline-block mt-0.5 px-1.5 py-0.5 rounded bg-amber-100 text-amber-800 font-semibold">
                            Stale ({rec.age_days}d old)
                          </span>
                        ) : (
                          <span className="inline-block mt-0.5 px-1.5 py-0.5 rounded bg-emerald-100 text-emerald-800 font-semibold">
                            Current
                          </span>
                        )}
                      </td>
                      <td className="py-3 px-3 text-xs text-gray-600 max-w-[180px]">
                        <div>{rec.source}</div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default LiveCropPrices;
