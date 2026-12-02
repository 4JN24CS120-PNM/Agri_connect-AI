import React from 'react';
import { NavLink } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { useLanguage } from '../../i18n';
import {
  LayoutDashboard,
  PlusCircle,
  Package,
  Gavel,
  Receipt,
  Award,
  TrendingUp,
  ShoppingBag,
  Bot,
  Wrench,
  Users,
  ShieldAlert,
  FileText,
  Truck,
  Warehouse,
  QrCode,
  UserCheck,
  Globe,
  BarChart3
} from 'lucide-react';

const Sidebar = () => {
  const { user } = useAuth();
  const { t } = useLanguage();

  if (!user) return null;

  const farmerLinks = [
    { to: '/farmer/dashboard', label: t('nav.dashboard'), icon: LayoutDashboard },
    { to: '/farmer/analytics', label: t('nav.analysis'), icon: BarChart3 },
    { to: '/farmer/listings/create', label: t('dashboard.list_crop'), icon: PlusCircle, highlight: true },
    { to: '/farmer/listings', label: t('nav.listings'), icon: Package },
    { to: '/farmer/bids', label: t('nav.live_bids'), icon: Gavel },
    { to: '/farmer/transactions', label: t('nav.transactions'), icon: Receipt },
    { to: '/farmer/groups', label: 'Collective Groups', icon: Users },
    { to: '/farmer/rewards', label: t('nav.rewards'), icon: Award },
    { to: '/transport', label: 'Freight Transport', icon: Truck },
    { to: '/storage', label: 'Cold Storage', icon: Warehouse },
    { to: '/support', label: 'Grievance Redressal', icon: ShieldAlert },
    { to: '/farmer/market-intelligence', label: t('nav.market_prices'), icon: TrendingUp },
    { to: '/live-crop-prices', label: t('nav.live_crop_prices'), icon: Globe },
    { to: '/equipment', label: t('nav.equipment'), icon: Wrench },
    { to: '/profile', label: 'My Profile & Voice', icon: UserCheck },
    { to: '/assistant', label: t('nav.assistant'), icon: Bot }
  ];

  const buyerLinks = [
    { to: '/buyer/dashboard', label: t('nav.dashboard'), icon: LayoutDashboard },
    { to: '/buyer/analytics', label: t('nav.analysis'), icon: BarChart3 },
    { to: '/buyer/marketplace', label: t('nav.marketplace'), icon: Package, highlight: true },
    { to: '/buyer/bids', label: t('nav.bids'), icon: Gavel },
    { to: '/buyer/transactions', label: t('nav.transactions'), icon: Receipt },
    { to: '/transport', label: 'Freight Transport', icon: Truck },
    { to: '/storage', label: 'Cold Storage', icon: Warehouse },
    { to: '/support', label: 'Dispute Redressal', icon: ShieldAlert },
    { to: '/farmer/market-intelligence', label: t('nav.market_prices'), icon: TrendingUp },
    { to: '/live-crop-prices', label: t('nav.live_crop_prices'), icon: Globe },
    { to: '/equipment', label: t('nav.equipment'), icon: Wrench },
    { to: '/profile', label: 'My Profile & Demands', icon: UserCheck },
    { to: '/assistant', label: t('nav.assistant'), icon: Bot }
  ];

  const transportLinks = [
    { to: '/transport/dashboard', label: 'Fleet & Loads Hub', icon: LayoutDashboard },
    { to: '/transport/analytics', label: t('nav.analysis'), icon: BarChart3 },
    { to: '/transport', label: 'Freight Requests', icon: Truck },
    { to: '/support', label: 'Transit Disputes', icon: ShieldAlert },
    { to: '/assistant', label: t('nav.assistant'), icon: Bot }
  ];

  const storageLinks = [
    { to: '/storage/dashboard', label: 'Facility & Capacity Hub', icon: LayoutDashboard },
    { to: '/warehouse/analytics', label: t('nav.analysis'), icon: BarChart3 },
    { to: '/storage', label: 'Storage Bookings', icon: Warehouse },
    { to: '/support', label: 'Grievances', icon: ShieldAlert },
    { to: '/assistant', label: t('nav.assistant'), icon: Bot }
  ];

  const equipmentOwnerLinks = [
    { to: '/equipment/owner', label: 'Owner Dashboard', icon: LayoutDashboard },
    { to: '/equipment/owner?tab=add', label: 'Add Your Equipment', icon: PlusCircle, highlight: true },
    { to: '/equipment', label: t('nav.equipment'), icon: Wrench },
    { to: '/profile', label: 'Owner Profile & Voice', icon: UserCheck },
    { to: '/support', label: 'Grievances & Support', icon: ShieldAlert },
    { to: '/assistant', label: t('nav.assistant'), icon: Bot }
  ];

  const adminLinks = [
    { to: '/admin/dashboard', label: 'Admin Overview', icon: LayoutDashboard },
    { to: '/support', label: 'Grievance Redressal', icon: ShieldAlert },
    { to: '/buyer/marketplace', label: 'Produce Listings', icon: Package },
    { to: '/equipment', label: t('nav.equipment'), icon: Wrench },
    { to: '/equipment/owner', label: 'Equipment Owner Hub', icon: PlusCircle },
    { to: '/transport', label: 'Logistics Fleet', icon: Truck },
    { to: '/storage', label: 'Storage Facilities', icon: Warehouse },
    { to: '/farmer/market-intelligence', label: 'Mandi Records', icon: TrendingUp },
    { to: '/live-crop-prices', label: t('nav.live_crop_prices'), icon: Globe },
    { to: '/assistant', label: t('nav.assistant'), icon: Bot }
  ];

  const roleLinksMap = {
    FARMER: farmerLinks,
    BUYER: buyerLinks,
    TRANSPORT: transportLinks,
    STORAGE: storageLinks,
    EQUIPMENT_OWNER: equipmentOwnerLinks,
    ADMIN: adminLinks
  };

  const links = roleLinksMap[user.role?.toUpperCase()] || [];

  return (
    <aside className="w-64 bg-white border-r border-earth-border hidden md:flex flex-col flex-shrink-0 min-h-[calc(100vh-4rem)]">
      {/* User Badge */}
      <div className="p-4 border-b border-earth-border bg-earth-subtle/50">
        <div className="flex items-center space-x-3">
          <div className="w-10 h-10 rounded-xl bg-forest text-white font-bold text-sm flex items-center justify-center shadow-sm">
            {user.name.charAt(0)}
          </div>
          <div className="overflow-hidden">
            <h4 className="text-sm font-bold text-gray-900 truncate">{user.name}</h4>
            <span className="inline-flex items-center text-[10px] font-bold px-2 py-0.5 rounded-full bg-forest-100 text-forest-800 uppercase tracking-wide">
              {user.role}
            </span>
          </div>
        </div>
      </div>

      {/* Nav List */}
      <nav className="p-3 space-y-1 flex-1 overflow-y-auto">
        {links.map((link) => {
          const Icon = link.icon;
          return (
            <NavLink
              key={link.to}
              to={link.to}
              end={
                link.to === '/farmer/dashboard' ||
                link.to === '/buyer/dashboard' ||
                link.to === '/admin/dashboard' ||
                link.to === '/storage/dashboard' ||
                link.to === '/transport/dashboard'
              }
              className={({ isActive }) =>
                `flex items-center space-x-3 px-3 py-2.5 rounded-xl text-xs font-semibold transition-all ${
                  isActive
                    ? 'bg-forest text-white shadow-sm'
                    : link.highlight
                    ? 'bg-leaf/10 text-leaf-dark hover:bg-leaf/20'
                    : 'text-gray-600 hover:text-gray-900 hover:bg-earth-subtle'
                }`
              }
            >
              <Icon className="w-4 h-4 flex-shrink-0" />
              <span className="truncate">{link.label}</span>
            </NavLink>
          );
        })}
      </nav>

      {/* Footer Banner */}
      <div className="p-4 border-t border-earth-border m-3 rounded-xl bg-forest-50 border border-forest-100 text-xs">
        <p className="font-bold text-forest flex items-center gap-1.5">
          <Award className="w-4 h-4 text-harvest" />
          AgriConnect Direct
        </p>
        <p className="text-[11px] text-gray-600 mt-1 leading-relaxed">
          Zero middleman fees. Transparent bidding powered by Socket.IO.
        </p>
      </div>
    </aside>
  );
};

export default Sidebar;
