import React, { useState, useEffect } from 'react';
import { useAuth } from '../../context/AuthContext';
import { useLanguage } from '../../i18n';
import api from '../../services/api';
import {
  Wallet,
  ArrowDownLeft,
  ArrowUpRight,
  ShieldCheck,
  CheckCircle2,
  AlertCircle,
  Sparkles,
  CreditCard,
  RefreshCw,
  Receipt
} from 'lucide-react';

const BuyerWallet = () => {
  const { user } = useAuth();
  const { t } = useLanguage();

  const [wallet, setWallet] = useState(null);
  const [loading, setLoading] = useState(true);
  const [depositAmount, setDepositAmount] = useState('');
  const [paymentMethod, setPaymentMethod] = useState('Sandbox UPI (Instant Simulation)');
  const [depositing, setDepositing] = useState(false);
  const [successMsg, setSuccessMsg] = useState('');
  const [errorMsg, setErrorMsg] = useState('');

  useEffect(() => {
    fetchWallet();
  }, []);

  const fetchWallet = async () => {
    setLoading(true);
    try {
      const res = await api.get('/wallet');
      setWallet(res.data);
    } catch (err) {
      setErrorMsg('Failed to load wallet account');
    } finally {
      setLoading(false);
    }
  };

  const handleDeposit = async (e) => {
    e.preventDefault();
    setErrorMsg('');
    setSuccessMsg('');

    const amt = parseFloat(depositAmount);
    if (isNaN(amt) || amt <= 0) {
      setErrorMsg('Please enter a valid deposit amount');
      return;
    }

    setDepositing(true);

    try {
      const idempotencyKey = `DEMO_TOPUP_${Date.now()}`;
      const res = await api.post('/wallet/deposit', {
        amount: amt,
        payment_method: paymentMethod,
        idempotency_key: idempotencyKey
      });

      setSuccessMsg(`₹${amt.toLocaleString()} credited successfully to your buyer wallet via Simulated Sandbox UPI [DEMO PAYMENT]!`);
      fetchWallet();
    } catch (err) {
      setErrorMsg(err.response?.data?.detail || 'Failed to process deposit');
    } finally {
      setDepositing(false);
    }
  };

  if (loading) {
    return (
      <div className="flex justify-center items-center h-64 text-sm text-gray-500">
        Loading wallet balance and transactions...
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-black text-gray-900 flex items-center gap-2">
            <Wallet className="w-6 h-6 text-forest" />
            {t('wallet.title')}
          </h1>
          <p className="text-xs text-gray-500 mt-0.5">
            Prepaid escrow balance for fast settlement and direct trade purchases
          </p>
        </div>

        <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-amber-50 border border-amber-200 text-amber-900 text-xs font-bold">
          <ShieldCheck className="w-4 h-4 text-amber-700" />
          {t('wallet.sandbox_note')}
        </div>
      </div>

      {/* Messages */}
      {successMsg && (
        <div className="p-3.5 rounded-xl bg-green-50 border border-green-200 text-green-800 text-xs flex items-center gap-2 font-bold animate-pulse">
          <CheckCircle2 className="w-5 h-5 text-green-600 flex-shrink-0" />
          <span>{successMsg}</span>
        </div>
      )}

      {errorMsg && (
        <div className="p-3.5 rounded-xl bg-red-50 border border-red-200 text-red-700 text-xs flex items-center gap-2">
          <AlertCircle className="w-4 h-4 flex-shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      {/* Top Section: Balance Card & Deposit Box */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Balance Card */}
        <div className="bg-gradient-to-br from-forest to-forest-light rounded-2xl p-6 text-white shadow-lg flex flex-col justify-between">
          <div>
            <div className="flex justify-between items-start">
              <span className="text-xs text-leaf-light font-bold uppercase tracking-wider">
                {t('wallet.balance')}
              </span>
              <span className="px-2 py-0.5 rounded bg-forest-900 text-harvest text-[10px] font-bold">
                INR (₹)
              </span>
            </div>
            <div className="text-4xl font-black mt-3 text-white">
              ₹{wallet?.balance?.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
            </div>
            <p className="text-xs text-gray-200 mt-1">
              Registered Buyer: <span className="font-bold text-white">{user?.name}</span>
            </p>
          </div>

          <div className="mt-6 pt-4 border-t border-forest-light/60 flex items-center justify-between text-xs text-leaf-light">
            <span>Instant Escrow Deduction</span>
            <span className="text-harvest font-bold">Safe & Sandbox Ready</span>
          </div>
        </div>

        {/* Deposit Box (Simulated Sandbox Flow) */}
        <div className="bg-white rounded-2xl p-6 border border-earth-border shadow-sm space-y-4 text-xs">
          <div>
            <h3 className="text-sm font-bold text-gray-900 flex items-center gap-2">
              <ArrowDownLeft className="w-4 h-4 text-forest" />
              {t('wallet.add_funds')}
            </h3>
            <p className="text-[11px] text-gray-500 mt-0.5">
              Simulate instant deposit to test bidding and transaction payments
            </p>
          </div>

          <form onSubmit={handleDeposit} className="space-y-3">
            <div>
              <label className="block font-bold text-gray-700 mb-1">
                {t('wallet.amount_label')}
              </label>
              <div className="flex gap-2 mb-2">
                {['10000', '25000', '50000', '100000'].map((val) => (
                  <button
                    key={val}
                    type="button"
                    onClick={() => setDepositAmount(val)}
                    className={`px-2.5 py-1 rounded-lg border text-[11px] font-semibold transition-all ${
                      depositAmount === val
                        ? 'bg-forest text-white border-forest'
                        : 'bg-gray-50 text-gray-700 border-gray-200 hover:bg-gray-100'
                    }`}
                  >
                    +₹{parseInt(val).toLocaleString()}
                  </button>
                ))}
              </div>
              <input
                type="number"
                step="1000"
                required
                value={depositAmount}
                onChange={(e) => setDepositAmount(e.target.value)}
                className="w-full px-3.5 py-2.5 rounded-xl border border-gray-300 focus:outline-none focus:ring-1 focus:ring-forest font-bold text-gray-900"
              />
            </div>

            <div>
              <label className="block font-bold text-gray-700 mb-1">Payment Method</label>
              <select
                value={paymentMethod}
                onChange={(e) => setPaymentMethod(e.target.value)}
                className="w-full px-3.5 py-2 rounded-xl border border-gray-300 bg-white"
              >
                <option value="Sandbox UPI (Instant Simulation)">Sandbox UPI (Instant Simulation)</option>
                <option value="Demo Net Banking (Virtual NEFT)">Demo Net Banking (Virtual NEFT)</option>
                <option value="Demo Mandi Escrow Deposit">Demo Mandi Escrow Deposit</option>
              </select>
            </div>

            <button
              type="submit"
              disabled={depositing}
              className="w-full py-2.5 rounded-xl bg-forest text-white font-bold text-xs hover:bg-forest-light shadow transition-all disabled:opacity-50"
            >
              {depositing ? 'Processing Sandbox Payment...' : t('wallet.deposit_btn')}
            </button>
          </form>
        </div>
      </div>

      {/* Wallet Transactions Ledger */}
      <div className="bg-white rounded-2xl border border-earth-border shadow-sm overflow-hidden">
        <div className="p-4 border-b border-earth-border flex items-center justify-between">
          <h3 className="text-sm font-bold text-gray-900 flex items-center gap-2">
            <Receipt className="w-4 h-4 text-forest" />
            {t('wallet.tx_history')}
          </h3>
          <span className="text-xs text-gray-500 font-semibold">
            {wallet?.recent_transactions?.length || 0} Records
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-earth-subtle/60 text-gray-600 border-b border-earth-border">
              <tr>
                <th className="py-2.5 px-4 font-bold">Type</th>
                <th className="py-2.5 px-4 font-bold">Reference ID</th>
                <th className="py-2.5 px-4 font-bold">Description</th>
                <th className="py-2.5 px-4 font-bold text-right">Amount</th>
                <th className="py-2.5 px-4 font-bold text-center">Date</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {wallet?.recent_transactions?.length === 0 ? (
                <tr>
                  <td colSpan="5" className="py-8 text-center text-gray-500">
                    No transactions recorded yet in this wallet.
                  </td>
                </tr>
              ) : (
                wallet?.recent_transactions?.map((tx) => (
                  <tr key={tx.id} className="hover:bg-earth-subtle/30 transition-colors">
                    <td className="py-3 px-4">
                      <span
                        className={`inline-flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-bold ${
                          tx.transaction_type === 'CREDIT'
                            ? 'bg-green-100 text-green-800'
                            : tx.transaction_type === 'DEBIT'
                            ? 'bg-red-100 text-red-800'
                            : 'bg-blue-100 text-blue-800'
                        }`}
                      >
                        {tx.transaction_type === 'CREDIT' ? (
                          <ArrowDownLeft className="w-3 h-3 text-green-700" />
                        ) : (
                          <ArrowUpRight className="w-3 h-3 text-red-700" />
                        )}
                        {tx.transaction_type}
                      </span>
                    </td>
                    <td className="py-3 px-4 font-mono text-gray-700 font-medium">
                      {tx.reference_id}
                    </td>
                    <td className="py-3 px-4 text-gray-800">
                      {tx.description}
                    </td>
                    <td
                      className={`py-3 px-4 font-bold text-right ${
                        tx.transaction_type === 'CREDIT' ? 'text-green-700' : 'text-red-700'
                      }`}
                    >
                      {tx.transaction_type === 'CREDIT' ? '+' : '-'}₹{tx.amount.toLocaleString()}
                    </td>
                    <td className="py-3 px-4 text-center text-gray-500 text-[11px]">
                      {new Date(tx.created_at).toLocaleDateString()}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

export default BuyerWallet;
