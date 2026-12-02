import { io } from 'socket.io-client';

const SOCKET_URL = import.meta.env.VITE_SOCKET_URL || window.location.origin;

class SocketService {
  constructor() {
    this.socket = null;
    this.connected = false;
  }

  connect() {
    if (this.socket && this.connected) return this.socket;

    this.socket = io(SOCKET_URL, {
      path: '/socket.io',
      transports: ['websocket', 'polling'],
      autoConnect: true,
      reconnection: true,
      reconnectionAttempts: 10,
      reconnectionDelay: 1000
    });

    this.socket.on('connect', () => {
      this.connected = true;
      console.log('[Socket.IO] Connected successfully:', this.socket.id);
    });

    this.socket.on('disconnect', () => {
      this.connected = false;
      console.log('[Socket.IO] Disconnected');
    });

    return this.socket;
  }

  joinListing(listingId) {
    if (!listingId) return;
    if (!this.socket) this.connect();
    this.socket?.emit('join_listing', { listing_id: listingId });
  }

  leaveListing(listingId) {
    if (!listingId) return;
    if (this.socket) {
      this.socket.emit('leave_listing', { listing_id: listingId });
    }
  }

  joinListingRoom(listingId) {
    this.joinListing(listingId);
  }

  leaveListingRoom(listingId) {
    this.leaveListing(listingId);
  }

  joinUserRoom(userId) {
    if (!this.socket) this.connect();
    this.socket.emit('join_user_room', { user_id: userId });
  }

  onNewBid(callback) {
    if (!this.socket) this.connect();
    this.socket.on('new_bid', callback);
  }

  onBidAccepted(callback) {
    if (!this.socket) this.connect();
    this.socket.on('bid_accepted', callback);
  }

  onListingClosed(callback) {
    if (!this.socket) this.connect();
    this.socket.on('listing_closed', callback);
  }

  onNotification(callback) {
    if (!this.socket) this.connect();
    this.socket.on('notification', callback);
  }

  off(event) {
    if (this.socket) {
      this.socket.off(event);
    }
  }

  disconnect() {
    if (this.socket) {
      this.socket.disconnect();
      this.socket = null;
      this.connected = false;
    }
  }
}

export const socketService = new SocketService();
export default socketService;
