from datetime import datetime, timedelta


def release_expired_locks(seats: list[dict], now: datetime | None = None) -> int:
    current_time = now or datetime.utcnow()
    released = 0
    for seat in seats:
        if seat["status"] == "LOCKED" and seat.get("locked_until") and seat["locked_until"] <= current_time:
            seat["status"] = "AVAILABLE"
            seat["locked_by_user_id"] = None
            seat["locked_until"] = None
            released += 1
    return released


def lock_seat(seat: dict, user_id: int, lock_minutes: int = 10, now: datetime | None = None) -> bool:
    current_time = now or datetime.utcnow()
    release_expired_locks([seat], now=current_time)

    if seat["status"] != "AVAILABLE":
        return False

    seat["status"] = "LOCKED"
    seat["locked_by_user_id"] = user_id
    seat["locked_until"] = current_time + timedelta(minutes=lock_minutes)
    return True


def confirm_seat_booking(seat: dict, user_id: int, now: datetime | None = None) -> bool:
    current_time = now or datetime.utcnow()
    if seat["status"] == "LOCKED" and seat.get("locked_by_user_id") == user_id:
        if seat.get("locked_until") and seat["locked_until"] > current_time:
            seat["status"] = "BOOKED"
            seat["locked_until"] = None
            return True
    return False
