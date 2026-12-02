import React, { useState } from 'react';
import { useNavigate, Link, useLocation } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { useLanguage } from '../../i18n';
import { Sprout, LogIn, AlertCircle, ShieldCheck, UserPlus } from 'lucide-react';
import VoiceFieldButton from '../../components/voice/VoiceFieldButton';

const Login = () => {
  const { login } = useAuth();
  const { t } = useLanguage();
  const navigate = useNavigate();
  const location = useLocation();

  const [identifier, setIdentifier] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const from = location.state?.from?.pathname || null;

  const handleSubmit = async (e) => {
    e?.preventDefault();
    setError('');

    if (!identifier.trim() || !password) {
      setError('Please enter your mobile number/email and password.');
      return;
    }

    setLoading(true);

    try {
      const data = await login({
        mobile_or_email: identifier.trim(),
        password: password
      });

      if (from) {
        navigate(from, { replace: true });
      } else if (data.role === 'FARMER') {
        navigate('/farmer/dashboard');
      } else if (data.role === 'BUYER') {
        navigate('/buyer/dashboard');
      } else if (data.role === 'TRANSPORT') {
        navigate('/transport/dashboard');
      } else if (data.role === 'STORAGE') {
        navigate('/storage/dashboard');
      } else if (data.role === 'EQUIPMENT_OWNER') {
        navigate('/equipment/owner');
      } else if (data.role === 'ADMIN') {
        navigate('/admin/dashboard');
      } else {
        navigate('/');
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Invalid mobile number/email or password');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-md mx-auto my-10 bg-white rounded-2xl shadow-xl border border-earth-border overflow-hidden">
      {/* Header */}
      <div className="bg-forest p-6 text-white text-center relative">
        <div className="w-14 h-14 mx-auto rounded-2xl bg-leaf flex items-center justify-center text-forest shadow-md mb-3">
          <Sprout className="w-8 h-8 stroke-[2.5]" />
        </div>
        <h2 className="text-xl font-bold">{t('nav.login')} to AgriConnect AI</h2>
        <p className="text-xs text-leaf-light mt-1">Direct Farmer-to-Market Trading & Live Bidding</p>
      </div>

      {/* Form */}
      <form onSubmit={handleSubmit} className="p-6 space-y-4">
        {error && (
          <div className="p-3 rounded-xl bg-red-50 border border-red-200 text-red-700 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 flex-shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <div>
          <div className="flex items-center justify-between mb-1">
            <label className="text-xs font-bold text-gray-700">
              Registered Mobile Number or Email
            </label>
            <VoiceFieldButton
              label="Mobile or Email"
              onTranscript={(val) => setIdentifier(val.replace(/\s+/g, ''))}
            />
          </div>
          <div className="relative">
            <input
              type="text"
              required
              value={identifier}
              onChange={(e) => setIdentifier(e.target.value)}
              className="w-full text-xs px-3.5 py-2.5 rounded-xl border border-gray-300 focus:outline-none focus:ring-2 focus:ring-forest focus:border-forest"
              placeholder="e.g. 9876543210 or yourname@example.com"
            />
          </div>
        </div>

        <div>
          <label className="block text-xs font-bold text-gray-700 mb-1">
            Password
          </label>
          <input
            type="password"
            required
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            className="w-full text-xs px-3.5 py-2.5 rounded-xl border border-gray-300 focus:outline-none focus:ring-2 focus:ring-forest focus:border-forest"
            placeholder="Enter your password"
          />
        </div>

        <button
          type="submit"
          disabled={loading}
          className="w-full py-3 rounded-xl bg-forest text-white font-bold text-xs hover:bg-forest-light transition-colors shadow-sm disabled:opacity-50 flex items-center justify-center gap-2"
        >
          {loading ? (
            <span>Signing In...</span>
          ) : (
            <>
              <LogIn className="w-4 h-4" />
              <span>{t('nav.login')}</span>
            </>
          )}
        </button>

        <div className="pt-4 border-t border-gray-100 space-y-2 text-center text-xs">
          <p className="text-gray-600">
            Don't have an account yet?
          </p>
          <Link
            to="/register"
            className="inline-flex items-center justify-center gap-2 w-full py-2.5 px-4 rounded-xl border-2 border-forest text-forest font-bold hover:bg-forest-50 transition-colors"
          >
            <UserPlus className="w-4 h-4" />
            <span>Create New Account (Farmer, Buyer, Transport, Storage)</span>
          </Link>
        </div>

        <div className="flex items-center justify-center gap-1.5 text-[11px] text-gray-500 pt-1">
          <ShieldCheck className="w-3.5 h-3.5 text-forest" />
          <span>Direct trading with live escrow & mandi price intelligence</span>
        </div>
      </form>
    </div>
  );
};

export default Login;
