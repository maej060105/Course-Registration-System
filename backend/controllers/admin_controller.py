"""Admin controller: manage rooms and view guests/reservations (tenant-scoped).
Handler signature: (user, body, params) -> (payload, status)."""
from config import db


def list_guests(user, body, params):
    tid = user["tenant_id"]
    rows = db.query(
        "SELECT id, full_name, email, phone, created_at FROM users "
        "WHERE tenant_id=%s AND role='guest' ORDER BY full_name", (tid,))
    return rows, 200


def all_reservations(user, body, params):
    tid = user["tenant_id"]
    rows = db.query(
        "SELECT v.id, v.check_in, v.check_out, v.status, v.nights, v.total_price, "
        "u.full_name, u.email, r.room_number, r.room_type "
        "FROM reservations v JOIN users u ON u.id=v.guest_id JOIN rooms r ON r.id=v.room_id "
        "WHERE v.tenant_id=%s ORDER BY v.check_in DESC", (tid,))
    return rows, 200


def create_room(user, body, params):
    tid, admin_id = user["tenant_id"], user["user_id"]
    required = ["room_number", "room_type", "price_per_night"]
    if any(body.get(k) in (None, "") for k in required):
        return {"error": "room_number, room_type and price_per_night are required"}, 400

    exists = db.query(
        "SELECT id FROM rooms WHERE tenant_id=%s AND room_number=%s",
        (tid, body["room_number"]), one=True)
    if exists:
        return {"error": "Room number already exists"}, 409

    try:
        price = round(float(body["price_per_night"]), 2)
        capacity = int(body.get("capacity", 2))
    except (TypeError, ValueError):
        return {"error": "price_per_night and capacity must be numbers"}, 400
    if price <= 0 or capacity < 1:
        return {"error": "price must be positive and capacity at least 1"}, 400

    status = body.get("status", "available")
    if status not in ("available", "maintenance"):
        return {"error": "status must be available or maintenance"}, 400

    new_id, _ = db.execute(
        "INSERT INTO rooms (tenant_id, room_number, room_type, price_per_night, "
        "capacity, status, created_by) VALUES (%s,%s,%s,%s,%s,%s,%s)",
        (tid, str(body["room_number"]).strip(), body["room_type"], price,
         capacity, status, admin_id))
    return {"message": "Room created", "room_id": new_id}, 201


def delete_room(user, body, params):
    tid = user["tenant_id"]
    room = db.query(
        "SELECT id FROM rooms WHERE id=%s AND tenant_id=%s",
        (params["room_id"], tid), one=True)
    if not room:
        return {"error": "Room not found"}, 404

    active = db.query(
        "SELECT COUNT(*) AS n FROM reservations "
        "WHERE room_id=%s AND status='booked' AND check_out >= CURRENT_DATE",
        (room["id"],), one=True)
    if active["n"]:
        return {"error": "Cannot delete: this room has active or upcoming bookings"}, 409

    db.execute("DELETE FROM reservations WHERE room_id=%s", (room["id"],))
    db.execute("DELETE FROM rooms WHERE id=%s", (room["id"],))
    return {"message": "Room deleted"}, 200
