"""Room controller: tenant-scoped room listing with live availability.
Handler signature: (user, body, params) -> (payload, status)."""
from config import db


def list_rooms(user, body, params):
    tenant_id = user["tenant_id"]
    rows = db.query(
        "SELECT r.id, r.room_number, r.room_type, r.price_per_night, r.capacity, r.status, "
        "EXISTS(SELECT 1 FROM reservations v WHERE v.room_id=r.id AND v.status='booked' "
        " AND v.check_out >= CURRENT_DATE) AS has_active_booking "
        "FROM rooms r WHERE r.tenant_id=%s ORDER BY r.room_number", (tenant_id,))
    return rows, 200
