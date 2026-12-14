"""Reservation controller: guests book/cancel rooms within their hotel (tenant).
Handler signature: (user, body, params) -> (payload, status)."""
import datetime
from config import db


def _parse_date(value):
    try:
        return datetime.date.fromisoformat(str(value))
    except Exception:
        return None


def my_reservations(user, body, params):
    uid, tid = user["user_id"], user["tenant_id"]
    rows = db.query(
        "SELECT v.id, v.check_in, v.check_out, v.status, v.total_price, "
        "r.room_number, r.room_type "
        "FROM reservations v JOIN rooms r ON r.id=v.room_id "
        "WHERE v.guest_id=%s AND v.tenant_id=%s ORDER BY v.check_in DESC", (uid, tid))
    return rows, 200


def book_room(user, body, params):
    uid, tid = user["user_id"], user["tenant_id"]
    room_id = body.get("room_id")
    check_in = _parse_date(body.get("check_in"))
    check_out = _parse_date(body.get("check_out"))
    today = datetime.date.today()

    if not room_id or not check_in or not check_out:
        return {"error": "room_id, check_in and check_out (YYYY-MM-DD) are required"}, 400
    if check_in < today:
        return {"error": "check_in cannot be in the past"}, 400
    if check_out <= check_in:
        return {"error": "check_out must be after check_in"}, 400

    room = db.query(
        "SELECT id, price_per_night, status FROM rooms WHERE id=%s AND tenant_id=%s",
        (room_id, tid), one=True)
    if not room:
        return {"error": "Room not found in your hotel"}, 404
    if room["status"] != "available":
        return {"error": "Room is under maintenance"}, 409

    overlap = db.query(
        "SELECT id FROM reservations WHERE room_id=%s AND status='booked' "
        "AND check_in < %s AND check_out > %s",
        (room_id, check_out.isoformat(), check_in.isoformat()), one=True)
    if overlap:
        return {"error": "Room is already booked for the selected dates"}, 409

    nights = (check_out - check_in).days
    total = nights * float(room["price_per_night"])
    new_id, _ = db.execute(
        "INSERT INTO reservations (tenant_id, guest_id, room_id, check_in, check_out, "
        "nights, total_price) VALUES (%s,%s,%s,%s,%s,%s,%s)",
        (tid, uid, room_id, check_in.isoformat(), check_out.isoformat(), nights, total))
    return {"message": "Room booked", "reservation_id": new_id,
            "nights": nights, "total_price": total}, 201


def cancel_reservation(user, body, params):
    uid, tid = user["user_id"], user["tenant_id"]
    _, affected = db.execute(
        "UPDATE reservations SET status='cancelled' "
        "WHERE id=%s AND guest_id=%s AND tenant_id=%s AND status='booked'",
        (params["res_id"], uid, tid))
    if not affected:
        return {"error": "Reservation not found or already cancelled"}, 404
    return {"message": "Reservation cancelled"}, 200
