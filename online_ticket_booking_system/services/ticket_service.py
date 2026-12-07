import uuid
from datetime import datetime


def verify_and_issue_ticket(booking: dict, gateway_txn_ref: str, gateway_paid_amount: int, gateway_status: str) -> dict:
    if gateway_status != "SUCCESS" or not gateway_txn_ref:
        booking["status"] = "PENDING_PAYMENT"
        return {"confirmed": False, "reason": "Payment failed or declined by gateway."}

    if int(gateway_paid_amount) != int(booking["total_fare"]):
        booking["status"] = "PENDING_PAYMENT"
        return {"confirmed": False, "reason": "Payment amount mismatch during server verification."}

    booking["status"] = "CONFIRMED"
    e_ticket_no = f"TKT-{uuid.uuid4().hex[:10].upper()}"
    return {
        "confirmed": True,
        "payment": {
            "booking_id": booking["booking_id"],
            "amount": int(gateway_paid_amount),
            "txn_ref": gateway_txn_ref,
            "status": "VERIFIED",
        },
        "ticket": {
            "booking_id": booking["booking_id"],
            "e_ticket_no": e_ticket_no,
            "issued_at": datetime.utcnow().isoformat(),
        },
    }
