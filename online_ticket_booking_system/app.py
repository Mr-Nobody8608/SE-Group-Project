from datetime import datetime, timedelta
from functools import wraps
from flask import Flask, flash, redirect, render_template, request, session, url_for
from config import Config
from services.auth_service import create_user_record, verify_user_credentials
from services.fare_service import calculate_refund_amount, calculate_total_fare
from services.seat_lock_service import confirm_seat_booking, lock_seat, release_expired_locks
from services.ticket_service import verify_and_issue_ticket

app = Flask(__name__)
app.config.from_object(Config)

USERS_BY_USERNAME: dict[str, dict] = {}
SCHEDULES: list[dict] = [
    {
        "schedule_id": 101,
        "service_code": "SV-202",
        "operator": "Coastal Express",
        "source": "Visakhapatnam",
        "destination": "Hyderabad",
        "service_type": "Express Coach",
        "departure": datetime.utcnow() + timedelta(days=3),
        "arrival": datetime.utcnow() + timedelta(days=3, hours=11),
        "base_fare": 4500,
        "class": "Standard / Economy",
        "seats": [
            {"seat_no": "A1", "status": "AVAILABLE", "locked_by_user_id": None, "locked_until": None},
            {"seat_no": "A2", "status": "AVAILABLE", "locked_by_user_id": None, "locked_until": None},
            {"seat_no": "B1", "status": "AVAILABLE", "locked_by_user_id": None, "locked_until": None},
            {"seat_no": "B2", "status": "BOOKED", "locked_by_user_id": None, "locked_until": None},
        ],
    }
]
BOOKINGS: list[dict] = []


def login_required(view_func):
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if "username" not in session:
            flash("Please log in first.", "warning")
            return redirect(url_for("login"))
        return view_func(*args, **kwargs)
    return wrapped


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "")
        name = request.form.get("name", "")
        email = request.form.get("email", "")
        phone = request.form.get("phone", "")
        password = request.form.get("password", "")

        if username.strip().lower() in USERS_BY_USERNAME:
            flash("That username is already taken. Choose another.", "danger")
            return render_template("register.html")

        try:
            user = create_user_record(username, name, email, phone, password, role="PASSENGER")
        except ValueError as exc:
            flash(str(exc), "danger")
            return render_template("register.html")

        user["user_id"] = len(USERS_BY_USERNAME) + 1
        USERS_BY_USERNAME[user["username"].lower()] = user
        flash("Account created! Log in with your chosen username and password.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        identifier = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "")
        user = USERS_BY_USERNAME.get(identifier)

        if user and verify_user_credentials(user["password_hash"], password):
            session.permanent = True
            session["user_id"] = user["user_id"]
            session["username"] = user["username"]
            session["role"] = user["role"]
            flash(f"Welcome back, {user['username']}!", "success")
            return redirect(url_for("search"))

        flash("Invalid username or password.", "danger")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out.", "info")
    return redirect(url_for("login"))


@app.route("/", methods=["GET"])
@app.route("/search", methods=["GET"])
@login_required
def search():
    source = request.args.get("source", "").strip()
    destination = request.args.get("destination", "").strip()

    for sched in SCHEDULES:
        release_expired_locks(sched["seats"])

    results = SCHEDULES
    if source:
        results = [s for s in results if source.lower() in s["source"].lower()]
    if destination:
        results = [s for s in results if destination.lower() in s["destination"].lower()]

    return render_template("search.html", schedules=results, source=source, destination=destination)


@app.route("/book/<int:schedule_id>", methods=["GET", "POST"])
@login_required
def book_ticket(schedule_id: int):
    schedule = next((s for s in SCHEDULES if s["schedule_id"] == schedule_id), None)
    if not schedule:
        flash("Schedule not found.", "danger")
        return redirect(url_for("search"))

    release_expired_locks(schedule["seats"])

    if request.method == "POST":
        seat_no = request.form.get("seat_no", "")
        passengers = int(request.form.get("passengers", "1"))
        discount = int(request.form.get("discount", "0") or 0)

        seat = next((x for x in schedule["seats"] if x["seat_no"] == seat_no), None)
        if not seat or not lock_seat(seat, session["user_id"], lock_minutes=app.config["SEAT_LOCK_MINUTES"]):
            flash("Selected seat is unavailable or already locked.", "danger")
            return redirect(url_for("book_ticket", schedule_id=schedule_id))

        fare_info = calculate_total_fare(
            base_fare=schedule["base_fare"],
            passengers=passengers,
            taxes_and_fees=app.config["DEFAULT_TAX_AND_FEES"],
            discount=discount,
        )

        booking = {
            "booking_id": len(BOOKINGS) + 1,
            "user_id": session["user_id"],
            "username": session["username"],
            "schedule_id": schedule["schedule_id"],
            "service_code": schedule["service_code"],
            "route": f"{schedule['source']} -> {schedule['destination']}",
            "departure": schedule["departure"],
            "seat_no": seat_no,
            "passengers": passengers,
            "fare_breakdown": fare_info,
            "total_fare": fare_info["total_fare"],
            "status": "PENDING_PAYMENT",
            "ticket": None,
        }
        BOOKINGS.append(booking)

        outcome = verify_and_issue_ticket(
            booking=booking,
            gateway_txn_ref=f"TXN-{booking['booking_id']}-{int(datetime.utcnow().timestamp())}",
            gateway_paid_amount=booking["total_fare"],
            gateway_status="SUCCESS",
        )

        if outcome["confirmed"] and confirm_seat_booking(seat, session["user_id"]):
            booking["ticket"] = outcome["ticket"]
            flash(f"Booking confirmed! E-Ticket: {outcome['ticket']['e_ticket_no']}", "success")
            return redirect(url_for("my_tickets"))

        seat["status"] = "AVAILABLE"
        seat["locked_by_user_id"] = None
        seat["locked_until"] = None
        flash(outcome.get("reason", "Payment could not be verified."), "danger")

    return render_template("booking.html", schedule=schedule)


@app.route("/tickets")
@login_required
def my_tickets():
    user_bookings = [b for b in BOOKINGS if b["user_id"] == session["user_id"]]
    return render_template("tickets.html", bookings=user_bookings)


@app.route("/tickets/<int:booking_id>/cancel", methods=["POST"])
@login_required
def cancel_ticket(booking_id: int):
    booking = next(
        (b for b in BOOKINGS if b["booking_id"] == booking_id and b["user_id"] == session["user_id"]),
        None,
    )
    if not booking or booking["status"] != "CONFIRMED":
        flash("Eligible confirmed booking not found.", "warning")
        return redirect(url_for("my_tickets"))

    refund = calculate_refund_amount(booking["total_fare"], booking["departure"])
    if not refund["allowed"]:
        flash("Cannot cancel after service departure.", "danger")
        return redirect(url_for("my_tickets"))

    schedule = next((s for s in SCHEDULES if s["schedule_id"] == booking["schedule_id"]), None)
    if schedule:
        seat = next((x for x in schedule["seats"] if x["seat_no"] == booking["seat_no"]), None)
        if seat:
            seat["status"] = "AVAILABLE"
            seat["locked_by_user_id"] = None
            seat["locked_until"] = None

    booking["status"] = "CANCELLED"
    booking["refund"] = refund
    flash(f"Ticket cancelled. Refund calculated: ₹{refund['refund_amount']} ({refund['refund_percent']}%).", "info")
    return redirect(url_for("my_tickets"))


if __name__ == "__main__":
    app.run(debug=True)
