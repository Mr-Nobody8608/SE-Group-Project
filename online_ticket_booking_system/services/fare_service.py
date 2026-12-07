from datetime import datetime


def calculate_total_fare(
    base_fare: int,
    passengers: int,
    taxes_and_fees: int = 800,
    discount: int = 0,
) -> dict:
    if base_fare < 0 or passengers < 1:
        raise ValueError("Base fare must be non-negative and passengers must be at least 1.")

    base_total = base_fare * passengers
    payable = max(0, round(base_total + taxes_and_fees - discount))
    return {
        "base_fare": base_fare,
        "passengers": passengers,
        "base_amount": base_total,
        "taxes_and_fees": taxes_and_fees,
        "discount": discount,
        "total_fare": payable,
    }


def calculate_refund_amount(total_fare_paid: int, departure_time: datetime, now: datetime | None = None) -> dict:
    current_time = now or datetime.utcnow()
    hours_before_departure = (departure_time - current_time).total_seconds() / 3600.0

    if hours_before_departure <= 0:
        return {"allowed": False, "refund_percent": 0, "refund_amount": 0, "reason": "Service already departed"}
    if hours_before_departure > 48:
        pct = 90
    elif hours_before_departure >= 24:
        pct = 75
    elif hours_before_departure >= 6:
        pct = 50
    else:
        pct = 0

    refund_amount = round(total_fare_paid * (pct / 100.0))
    return {
        "allowed": True,
        "refund_percent": pct,
        "refund_amount": refund_amount,
        "reason": f"{pct}% refund applied ({hours_before_departure:.1f}h prior to departure)",
    }
