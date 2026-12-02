import React, { createContext, useContext, useState, useEffect } from 'react';
import { authService } from '../services/authService';
import socketService from '../services/socketService';

const AuthContext = createContext();

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(() => authService.getCurrentUser());
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const initAuth = async () => {
      const storedUser = authService.getCurrentUser();
      const token = localStorage.getItem('agriconnect_token');
      if (storedUser && token) {
        setUser(storedUser);
        socketService.connect();
        socketService.joinUserRoom(storedUser.user_id);
        try {
          const me = await authService.getProfile();
          if (me && me.role) {
            const synced = {
              ...storedUser,
              user_id: me.id ?? storedUser.user_id,
              name: me.name ?? storedUser.name,
              email: me.email ?? storedUser.email,
              mobile: me.mobile ?? storedUser.mobile,
              role: me.role,
              preferred_language: me.preferred_language ?? storedUser.preferred_language,
              location: me.location ?? storedUser.location,
              is_super_admin: Boolean(me.is_super_admin),
              verification_status: me.verification_status ?? storedUser.verification_status,
            };
            setUser(synced);
            localStorage.setItem('agriconnect_user', JSON.stringify(synced));
          }
        } catch (err) {
          if (err?.response?.status === 401 || err?.response?.status === 404) {
            authService.logout();
            setUser(null);
          }
        }
      }
      setLoading(false);
    };
    initAuth();
  }, []);

  const login = async (credentials) => {
    const data = await authService.login(credentials);
    setUser(data);
    socketService.connect();
    socketService.joinUserRoom(data.user_id);
    return data;
  };

  const register = async (userData) => {
    const data = await authService.register(userData);
    setUser(data);
    socketService.connect();
    socketService.joinUserRoom(data.user_id);
    return data;
  };

  const logout = () => {
    authService.logout();
    setUser(null);
  };

  const updateUser = (updatedUser) => {
    const merged = { ...user, ...updatedUser };
    setUser(merged);
    localStorage.setItem('agriconnect_user', JSON.stringify(merged));
  };

  const isFarmer = user?.role === 'FARMER';
  const isBuyer = user?.role === 'BUYER';
  const isAdmin = user?.role === 'ADMIN';
  const isTransport = user?.role === 'TRANSPORT';
  const isStorage = user?.role === 'STORAGE';
  const isEquipmentOwner = user?.role === 'EQUIPMENT_OWNER';

  return (
    <AuthContext.Provider value={{
      user,
      loading,
      isAuthenticated: !!user,
      isFarmer,
      isBuyer,
      isAdmin,
      isTransport,
      isStorage,
      isEquipmentOwner,
      login,
      register,
      logout,
      updateUser
    }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => useContext(AuthContext);
