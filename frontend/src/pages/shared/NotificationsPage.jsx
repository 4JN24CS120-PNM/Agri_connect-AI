import React, { useState, useEffect } from 'react';
import { useAuth } from '../../context/AuthContext';
import api from '../../services/api';
import { Bell, CheckCircle2 } from 'lucide-react';

const NotificationsPage = () => {
  const [notifications, setNotifications] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchNotes();
  }, []);

  const fetchNotes = async () => {
    try {
      const res = await api.get('/notifications');
      setNotifications(res.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const markAllRead = async () => {
    try {
      await api.put('/notifications/read-all');
      setNotifications((prev) => prev.map((n) => ({ ...n, is_read: true })));
    } catch (err) {
      console.error(err);
    }
  };

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-xl font-black text-gray-900 flex items-center gap-2">
            <Bell className="w-6 h-6 text-forest" />
            Live System & Bidding Notifications
          </h1>
          <p className="text-xs text-gray-500 mt-0.5">
            Real-time auction alerts, bid updates, and trade confirmations
          </p>
        </div>

        <button
          onClick={markAllRead}
          className="text-xs font-bold text-forest hover:underline"
        >
          Mark all as read
        </button>
      </div>

      <div className="bg-white rounded-2xl border border-earth-border shadow-sm divide-y divide-gray-100 text-xs">
        {loading ? (
          <div className="p-8 text-center text-gray-500">Loading notifications...</div>
        ) : notifications.length === 0 ? (
          <div className="p-8 text-center text-gray-500">No notifications yet.</div>
        ) : (
          notifications.map((n) => (
            <div
              key={n.id}
              className={`p-4 flex items-start justify-between gap-3 ${
                !n.is_read ? 'bg-forest-50/40' : ''
              }`}
            >
              <div>
                <h4 className="font-bold text-gray-900">{n.title}</h4>
                <p className="text-gray-600 mt-0.5 leading-relaxed">{n.message}</p>
                <span className="text-[10px] text-gray-400 mt-1 block">
                  {new Date(n.created_at).toLocaleString()}
                </span>
              </div>
              <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-gray-100 text-gray-600">
                {n.notification_type}
              </span>
            </div>
          ))
        )}
      </div>
    </div>
  );
};

export default NotificationsPage;
