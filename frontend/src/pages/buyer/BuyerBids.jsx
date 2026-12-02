import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { useLanguage } from '../../i18n';
import { biddingService } from '../../services/biddingService';
import { Gavel, Clock, MapPin, ArrowRight } from 'lucide-react';

const BuyerBids = () => {
  const { user } = useAuth();
  const { t } = useLanguage();

  const [bids, setBids] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchBids();
  }, []);

  const fetchBids = async () => {
    try {
      const data = await biddingService.getMyBids();
      setBids(data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-xl font-black text-gray-900 flex items-center gap-2">
            <Gavel className="w-6 h-6 text-forest" />
            My Submitted Bids
          </h1>
          <p className="text-xs text-gray-500 mt-0.5">
            Track your competitive offers, active standings, and won harvests
          </p>
        </div>

        <Link
          to="/buyer/marketplace"
          className="px-4 py-2 bg-forest text-white rounded-xl text-xs font-bold hover:bg-forest-light"
        >
          Browse Open Auctions
        </Link>
      </div>

      <div className="bg-white rounded-2xl border border-earth-border shadow-sm overflow-hidden">
        {loading ? (
          <div className="py-16 text-center text-gray-500 text-xs">Loading submitted bids...</div>
        ) : bids.length === 0 ? (
          <div className="py-16 text-center text-gray-500 text-xs">
            No bids placed yet.{' '}
            <Link to="/buyer/marketplace" className="text-forest font-bold underline">
              Explore Produce Marketplace
            </Link>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-earth-subtle/60 text-gray-600 border-b border-earth-border">
                <tr>
                  <th className="py-3 px-4 font-bold">Produce</th>
                  <th className="py-3 px-4 font-bold text-forest">Your Bid Rate</th>
                  <th className="py-3 px-4 font-bold">Requested Quantity</th>
                  <th className="py-3 px-4 font-bold">Total Bid Amount</th>
                  <th className="py-3 px-4 font-bold">Status</th>
                  <th className="py-3 px-4 font-bold">Submission Date</th>
                  <th className="py-3 px-4 font-bold text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {bids.map((b) => (
                  <tr key={b.id} className="hover:bg-earth-subtle/30 transition-colors">
                    <td className="py-3 px-4 font-bold text-gray-900">
                      {b.crop_name}
                      <span className="text-[10px] text-gray-500 block">Lot #{b.listing_id}</span>
                    </td>
                    <td className="py-3 px-4 font-black text-forest">
                      ₹{b.bid_amount?.toLocaleString()}
                    </td>
                    <td className="py-3 px-4 text-gray-700">
                      {b.requested_quantity}
                    </td>
                    <td className="py-3 px-4 font-bold text-gray-900">
                      ₹{b.total_bid_amount?.toLocaleString()}
                    </td>
                    <td className="py-3 px-4">
                      <span
                        className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                          b.status === 'ACCEPTED'
                            ? 'bg-green-100 text-green-800'
                            : b.status === 'REJECTED'
                            ? 'bg-red-100 text-red-800'
                            : 'bg-emerald-100 text-emerald-800'
                        }`}
                      >
                        {b.status}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-gray-500 text-[11px]">
                      {new Date(b.created_at).toLocaleString()}
                    </td>
                    <td className="py-3 px-4 text-right space-x-2 whitespace-nowrap">
                      {b.status === 'ACCEPTED' && (
                        <Link
                          to="/buyer/transactions"
                          className="inline-block px-2.5 py-1 rounded-lg bg-forest text-white text-[11px] font-bold hover:bg-forest-light"
                        >
                          Pay Now (Cashfree) →
                        </Link>
                      )}
                      <Link
                        to={`/buyer/listings/${b.listing_id}`}
                        className="text-xs text-forest font-bold hover:underline"
                      >
                        Auction Room →
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};

export default BuyerBids;
