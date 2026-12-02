import socketio
import logging

logger = logging.getLogger("agriconnect.sockets")

# Create Async Server with CORS allowed
sio = socketio.AsyncServer(
    async_mode="asgi",
    cors_allowed_origins="*"
)

@sio.event
async def connect(sid, environ, auth=None):
    logger.info(f"Socket connected: {sid}")
    # Optional auth token inspection
    await sio.emit("connected", {"sid": sid, "status": "online"}, to=sid)

@sio.event
async def disconnect(sid):
    logger.info(f"Socket disconnected: {sid}")

@sio.event
async def join_listing(sid, data):
    listing_id = data.get("listing_id") if isinstance(data, dict) else data
    if listing_id:
        room = f"listing_{listing_id}"
        await sio.enter_room(sid, room)
        logger.info(f"Client {sid} joined room {room}")
        await sio.emit("room_joined", {"room": room, "status": "success"}, to=sid)

@sio.event
async def leave_listing(sid, data):
    listing_id = data.get("listing_id") if isinstance(data, dict) else data
    if listing_id:
        room = f"listing_{listing_id}"
        await sio.leave_room(sid, room)
        logger.info(f"Client {sid} left room {room}")

@sio.event
async def join_user_room(sid, data):
    user_id = data.get("user_id") if isinstance(data, dict) else data
    if user_id:
        room = f"user_{user_id}"
        await sio.enter_room(sid, room)
        logger.info(f"Client {sid} joined user room {room}")

async def broadcast_new_bid(listing_id: int, bid_data: dict):
    room = f"listing_{listing_id}"
    await sio.emit("new_bid", bid_data, room=room)
    # Also broadcast general market activity
    await sio.emit("market_activity", {"type": "NEW_BID", "listing_id": listing_id, "amount": bid_data.get("bid_amount")})

async def broadcast_bid_accepted(listing_id: int, transaction_data: dict):
    room = f"listing_{listing_id}"
    await sio.emit("bid_accepted", transaction_data, room=room)
    await sio.emit("listing_closed", {"listing_id": listing_id}, room=room)

async def send_user_notification(user_id: int, notification_data: dict):
    room = f"user_{user_id}"
    await sio.emit("notification", notification_data, room=room)
