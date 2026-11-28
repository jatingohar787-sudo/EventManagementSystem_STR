from contextlib import contextmanager
from datetime import date
from functools import wraps
import os
import re
import secrets
from urllib.parse import urlparse

from dotenv import load_dotenv
from flask import (
    Flask,
    abort,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from db import get_db_connection

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY") or secrets.token_hex(32)
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

ALLOWED_CATEGORIES = ("Music", "Workshop", "Sports", "Art", "Technology", "Other")
ALLOWED_BOOKING_STATUSES = ("Pending", "Confirmed", "Cancelled")
EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@contextmanager
def db_session(dictionary=False):
    """Manage a MySQL connection and cursor with automatic rollback and cleanup."""
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=dictionary)
        yield connection, cursor
    except Exception:
        if connection and connection.is_connected():
            connection.rollback()
        raise
    finally:
        if cursor:
            cursor.close()
        if connection and connection.is_connected():
            connection.close()


def get_csrf_token():
    """Return or initialize the per-session CSRF token."""
    token = session.get("_csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["_csrf_token"] = token
    return token


@app.context_processor
def inject_globals():
    """Expose session user/admin state and CSRF helper to all Jinja templates."""
    return {
        "csrf_token": get_csrf_token,
        "current_user": (
            {
                "id": session.get("user_id"),
                "name": session.get("user_name"),
            }
            if session.get("user_id")
            else None
        ),
        "current_admin": (
            {
                "id": session.get("admin_id"),
                "username": session.get("admin_username"),
            }
            if session.get("admin_id")
            else None
        ),
        "allowed_categories": ALLOWED_CATEGORIES,
    }


@app.before_request
def protect_against_csrf():
    """Validate CSRF token on all POST requests."""
    if request.method == "POST":
        expected = session.get("_csrf_token")
        provided = request.form.get("csrf_token") or request.headers.get("X-CSRFToken")
        if not expected or not provided or not secrets.compare_digest(expected, provided):
            abort(403)


def login_required(view):
    """Require an authenticated user session."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login", next=request.full_path.rstrip("?")))
        return view(*args, **kwargs)

    return wrapped


def admin_required(view):
    """Require an authenticated administrator session."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "admin_id" not in session:
            flash("Please log in as an administrator.", "warning")
            return redirect(url_for("admin_login"))
        return view(*args, **kwargs)

    return wrapped


def is_safe_next_url(target):
    """Check whether a redirect target is a safe local path."""
    if not target:
        return False
    parsed = urlparse(target)
    return not parsed.scheme and not parsed.netloc and target.startswith("/") and not target.startswith("//")


def validate_event_form(form, *, allow_past_date=False):
    """Validate and normalize event form fields for add/edit endpoints."""
    title = form.get("title", "").strip()
    category = form.get("category", "").strip()
    description = form.get("description", "").strip()
    event_date_str = form.get("event_date", "").strip()
    venue = form.get("venue", "").strip()

    if not title or len(title) > 150:
        raise ValueError("Event title must be between 1 and 150 characters.")

    if category not in ALLOWED_CATEGORIES:
        raise ValueError("Please select a valid category.")

    if not description or len(description) < 10:
        raise ValueError("Description must contain at least 10 characters.")

    if not venue or len(venue) > 150:
        raise ValueError("Venue must be between 1 and 150 characters.")

    try:
        parsed_date = date.fromisoformat(event_date_str)
    except ValueError as exc:
        raise ValueError("Please enter a valid event date.") from exc

    if not allow_past_date and parsed_date < date.today():
        raise ValueError("Event date cannot be in the past.")

    try:
        price = float(form.get("price", ""))
        capacity = int(form.get("capacity", ""))
    except (TypeError, ValueError) as exc:
        raise ValueError("Price and capacity must be valid numbers.") from exc

    if price < 0 or price > 999999.99:
        raise ValueError("Price must be between 0 and 999,999.99.")

    if capacity < 1 or capacity > 100000:
        raise ValueError("Capacity must be at least 1.")

    return title, category, description, event_date_str, venue, round(price, 2), capacity


def format_event_row(row):
    """Normalize numeric/boolean fields on an event dictionary returned from SQL."""
    row["price"] = float(row["price"])
    row["capacity"] = int(row["capacity"] or 0)
    row["booked_seats"] = int(row.get("booked_seats") or 0)
    row["available_seats"] = max(0, row["capacity"] - row["booked_seats"])
    row["is_upcoming"] = bool(row.get("is_upcoming"))
    return row


@app.route("/")
@app.route("/index.html")
def home():
    stats = {"total_events": 0, "upcoming_events": 0, "total_users": 0}
    try:
        with db_session(dictionary=True) as (_, cursor):
            cursor.execute("""
                SELECT
                    COUNT(*) AS total_events,
                    SUM(CASE WHEN event_date >= CURDATE() THEN 1 ELSE 0 END) AS upcoming_events
                FROM events
            """)
            event_stats = cursor.fetchone() or {}
            cursor.execute("SELECT COUNT(*) AS total_users FROM users")
            user_stats = cursor.fetchone() or {}
            stats = {
                "total_events": int(event_stats.get("total_events") or 0),
                "upcoming_events": int(event_stats.get("upcoming_events") or 0),
                "total_users": int(user_stats.get("total_users") or 0),
            }
    except Exception:
        app.logger.exception("Home stats loading error")

    return render_template("index.html", stats=stats)


@app.route("/events")
@app.route("/events.html")
def events():
    return render_template("events.html")


@app.route("/events/<int:event_id>")
def event_details_by_id(event_id):
    return render_template("event_details.html", event_id=event_id)


@app.route("/event-details.html")
def event_details():
    event_id = request.args.get("id", type=int)
    return render_template("event_details.html", event_id=event_id)


@app.route("/register", methods=["GET", "POST"])
@app.route("/register.html", methods=["GET", "POST"])
def register():
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if len(full_name) < 2 or len(full_name) > 100:
            flash("Full name must be between 2 and 100 characters.", "danger")
            return redirect(url_for("register"))

        if not EMAIL_REGEX.match(email) or len(email) > 100:
            flash("Please enter a valid email address.", "danger")
            return redirect(url_for("register"))

        if len(password) < 6:
            flash("Password must contain at least 6 characters.", "danger")
            return redirect(url_for("register"))

        if password != confirm_password:
            flash("Passwords do not match.", "danger")
            return redirect(url_for("register"))

        try:
            with db_session() as (connection, cursor):
                cursor.execute("SELECT user_id FROM users WHERE email = %s", (email,))
                if cursor.fetchone():
                    flash("This email is already registered.", "danger")
                    return redirect(url_for("register"))

                hashed_password = generate_password_hash(password)
                cursor.execute(
                    "INSERT INTO users (full_name, email, password) VALUES (%s, %s, %s)",
                    (full_name, email, hashed_password),
                )
                connection.commit()

            flash("Registration successful! Please log in.", "success")
            return redirect(url_for("login"))

        except Exception:
            app.logger.exception("Registration error")
            flash("Registration failed. Please try again.", "danger")

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
@app.route("/login.html", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    next_url = request.args.get("next") or request.form.get("next") or ""

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        try:
            with db_session(dictionary=True) as (_, cursor):
                cursor.execute(
                    "SELECT user_id, full_name, email, password FROM users WHERE email = %s",
                    (email,),
                )
                user = cursor.fetchone()

            if user and check_password_hash(user["password"], password):
                session["user_id"] = user["user_id"]
                session["user_name"] = user["full_name"]
                flash("Welcome back! Login successful.", "success")
                if is_safe_next_url(next_url):
                    return redirect(next_url)
                return redirect(url_for("dashboard"))

            flash("Invalid email or password.", "danger")

        except Exception:
            app.logger.exception("Login error")
            flash("Login failed. Please try again.", "danger")

    return render_template("login.html", next_url=next_url)


@app.route("/admin/login", methods=["GET", "POST"])
@app.route("/admin-login", methods=["GET", "POST"])
def admin_login():
    if "admin_id" in session:
        return redirect(url_for("admin"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        try:
            with db_session(dictionary=True) as (_, cursor):
                cursor.execute(
                    """
                    SELECT admin_id, username, email, password
                    FROM admins
                    WHERE username = %s OR email = %s
                    """,
                    (username, username.lower()),
                )
                admin_user = cursor.fetchone()

            if admin_user and check_password_hash(admin_user["password"], password):
                session["admin_id"] = admin_user["admin_id"]
                session["admin_username"] = admin_user["username"]
                flash("Admin login successful!", "success")
                return redirect(url_for("admin"))

            flash("Invalid admin username or password.", "danger")

        except Exception:
            app.logger.exception("Admin login error")
            flash("Unable to log in. Please try again.", "danger")

    return render_template("admin_login.html")


@app.route("/dashboard")
@app.route("/dashboard.html")
@login_required
def dashboard():
    try:
        with db_session(dictionary=True) as (_, cursor):
            cursor.execute(
                """
                SELECT
                    b.booking_id,
                    e.event_id,
                    e.title,
                    e.category,
                    DATE_FORMAT(e.event_date, '%d %b %Y') AS event_date,
                    (e.event_date < CURDATE()) AS is_past,
                    e.venue,
                    e.price,
                    b.quantity,
                    DATE_FORMAT(b.booking_date, '%d %b %Y, %h:%i %p') AS booking_date,
                    b.status
                FROM bookings b
                JOIN events e ON b.event_id = e.event_id
                WHERE b.user_id = %s
                ORDER BY b.booking_date DESC
                """,
                (session["user_id"],),
            )
            bookings = cursor.fetchall()

        upcoming_events = 0
        confirmed_tickets = 0
        total_spent = 0.0

        for booking in bookings:
            booking["price"] = float(booking["price"])
            booking["total_amount"] = round(booking["price"] * booking["quantity"], 2)
            booking["is_past"] = bool(booking["is_past"])
            status_lower = (booking["status"] or "").lower()
            if status_lower != "cancelled":
                confirmed_tickets += booking["quantity"]
                total_spent += booking["total_amount"]
                if not booking["is_past"]:
                    upcoming_events += 1

        return render_template(
            "dashboard.html",
            user_name=session.get("user_name"),
            bookings=bookings,
            total_bookings=len(bookings),
            upcoming_events=upcoming_events,
            confirmed_tickets=confirmed_tickets,
            total_spent=round(total_spent, 2),
        )

    except Exception:
        app.logger.exception("Dashboard loading error")
        flash("Unable to load dashboard. Please try again.", "danger")
        return redirect(url_for("home"))


@app.route("/logout")
def logout():
    session.pop("user_id", None)
    session.pop("user_name", None)
    flash("You have been logged out successfully.", "success")
    return redirect(url_for("home"))


@app.route("/book-event/<int:event_id>", methods=["POST"])
@login_required
def book_event(event_id):
    try:
        quantity = int(request.form.get("quantity", 1))
    except (TypeError, ValueError):
        flash("Please enter a valid number of seats.", "danger")
        return redirect(url_for("event_details_by_id", event_id=event_id))

    if quantity < 1 or quantity > 10:
        flash("You can book between 1 and 10 seats per order.", "danger")
        return redirect(url_for("event_details_by_id", event_id=event_id))

    try:
        with db_session(dictionary=True) as (connection, cursor):
            # Lock the event row to prevent simultaneous overbooking.
            cursor.execute(
                """
                SELECT event_id, title, capacity,
                       (event_date >= CURDATE()) AS is_upcoming
                FROM events
                WHERE event_id = %s
                FOR UPDATE
                """,
                (event_id,),
            )
            event = cursor.fetchone()

            if not event:
                connection.rollback()
                flash("Event not found.", "danger")
                return redirect(url_for("events"))

            if not event["is_upcoming"]:
                connection.rollback()
                flash("This event has already ended and is closed for booking.", "danger")
                return redirect(url_for("event_details_by_id", event_id=event_id))

            cursor.execute(
                """
                SELECT COALESCE(SUM(quantity), 0) AS booked
                FROM bookings
                WHERE event_id = %s AND LOWER(status) != 'cancelled'
                """,
                (event_id,),
            )
            booked = int(cursor.fetchone()["booked"])
            available = int(event["capacity"]) - booked

            if quantity > available:
                connection.rollback()
                flash(
                    f"Only {max(0, available)} seat(s) are currently available for this event.",
                    "danger",
                )
                return redirect(url_for("event_details_by_id", event_id=event_id))

            cursor.execute(
                """
                INSERT INTO bookings (user_id, event_id, quantity, status)
                VALUES (%s, %s, %s, 'Confirmed')
                """,
                (session["user_id"], event_id, quantity),
            )
            connection.commit()

        flash("Your event booking is confirmed!", "success")
        return redirect(url_for("dashboard"))

    except Exception:
        app.logger.exception("Booking error")
        flash("Booking failed. Please try again.", "danger")
        return redirect(url_for("event_details_by_id", event_id=event_id))


@app.route("/cancel-booking/<int:booking_id>", methods=["POST"])
@login_required
def cancel_booking(booking_id):
    try:
        with db_session(dictionary=True) as (connection, cursor):
            cursor.execute(
                """
                SELECT b.booking_id, b.status, e.event_date
                FROM bookings b
                JOIN events e ON b.event_id = e.event_id
                WHERE b.booking_id = %s AND b.user_id = %s
                FOR UPDATE
                """,
                (booking_id, session["user_id"]),
            )
            booking = cursor.fetchone()

            if not booking:
                flash("Booking not found.", "danger")
                return redirect(url_for("dashboard"))

            if booking["status"].lower() == "cancelled":
                flash("This booking is already cancelled.", "warning")
                return redirect(url_for("dashboard"))

            if booking["event_date"] < date.today():
                flash("Past events cannot be cancelled.", "danger")
                return redirect(url_for("dashboard"))

            cursor.execute(
                """
                UPDATE bookings
                SET status = 'Cancelled'
                WHERE booking_id = %s AND user_id = %s
                """,
                (booking_id, session["user_id"]),
            )
            connection.commit()

        flash("Booking cancelled successfully.", "success")

    except Exception:
        app.logger.exception("Booking cancellation error")
        flash("Unable to cancel booking. Please try again.", "danger")

    return redirect(url_for("dashboard"))


@app.route("/admin")
@app.route("/admin.html")
@admin_required
def admin():
    try:
        with db_session(dictionary=True) as (_, cursor):
            cursor.execute("SELECT COUNT(*) AS total FROM events")
            total_events = int(cursor.fetchone()["total"])

            cursor.execute("SELECT COUNT(*) AS total FROM users")
            total_users = int(cursor.fetchone()["total"])

            cursor.execute("SELECT COUNT(*) AS total FROM bookings")
            total_bookings = int(cursor.fetchone()["total"])

            cursor.execute("SELECT COUNT(*) AS total FROM contact_messages")
            total_messages = int(cursor.fetchone()["total"])

            cursor.execute(
                """
                SELECT COALESCE(SUM(b.quantity * e.price), 0) AS revenue
                FROM bookings b
                JOIN events e ON b.event_id = e.event_id
                WHERE LOWER(b.status) = 'confirmed'
                """
            )
            confirmed_revenue = float(cursor.fetchone()["revenue"])

            cursor.execute(
                """
                SELECT
                    e.event_id,
                    e.title,
                    e.category,
                    DATE_FORMAT(e.event_date, '%Y-%m-%d') AS event_date,
                    (e.event_date >= CURDATE()) AS is_upcoming,
                    e.venue,
                    e.price,
                    e.capacity,
                    COALESCE(SUM(CASE WHEN LOWER(b.status) != 'cancelled' THEN b.quantity ELSE 0 END), 0) AS booked_seats
                FROM events e
                LEFT JOIN bookings b ON e.event_id = b.event_id
                GROUP BY e.event_id
                ORDER BY e.event_date ASC
                """
            )
            events_list = [format_event_row(row) for row in cursor.fetchall()]

            cursor.execute(
                """
                SELECT
                    b.booking_id,
                    u.full_name,
                    u.email AS user_email,
                    e.title AS event_title,
                    DATE_FORMAT(b.booking_date, '%d %b %Y, %h:%i %p') AS booking_date,
                    b.quantity,
                    (b.quantity * e.price) AS total_amount,
                    b.status
                FROM bookings b
                JOIN users u ON b.user_id = u.user_id
                JOIN events e ON b.event_id = e.event_id
                ORDER BY b.booking_date DESC
                """
            )
            bookings = cursor.fetchall()
            for b in bookings:
                b["total_amount"] = float(b["total_amount"])

            cursor.execute(
                """
                SELECT
                    message_id,
                    name,
                    email,
                    message,
                    DATE_FORMAT(submitted_at, '%d %b %Y, %h:%i %p') AS submitted_at
                FROM contact_messages
                ORDER BY submitted_at DESC
                """
            )
            messages = cursor.fetchall()

        return render_template(
            "admin.html",
            total_events=total_events,
            total_users=total_users,
            total_bookings=total_bookings,
            total_messages=total_messages,
            confirmed_revenue=round(confirmed_revenue, 2),
            events=events_list,
            bookings=bookings,
            messages=messages,
        )

    except Exception:
        app.logger.exception("Admin dashboard error")
        flash("Unable to load dashboard statistics.", "danger")
        return render_template(
            "admin.html",
            total_events=0,
            total_users=0,
            total_bookings=0,
            total_messages=0,
            confirmed_revenue=0.0,
            events=[],
            bookings=[],
            messages=[],
        )


@app.route("/admin/update-booking/<int:booking_id>", methods=["POST"])
@admin_required
def update_booking_status(booking_id):
    status = request.form.get("status", "").strip()

    if status not in ALLOWED_BOOKING_STATUSES:
        flash("Invalid booking status.", "danger")
        return redirect(url_for("admin"))

    try:
        with db_session(dictionary=True) as (connection, cursor):
            cursor.execute(
                """
                SELECT b.booking_id, b.event_id, b.quantity, b.status, e.capacity
                FROM bookings b
                JOIN events e ON b.event_id = e.event_id
                WHERE b.booking_id = %s
                FOR UPDATE
                """,
                (booking_id,),
            )
            booking = cursor.fetchone()

            if not booking:
                flash("Booking not found.", "danger")
                return redirect(url_for("admin"))

            # Re-activating a cancelled booking must respect available event capacity.
            if booking["status"].lower() == "cancelled" and status.lower() != "cancelled":
                cursor.execute(
                    """
                    SELECT COALESCE(SUM(quantity), 0) AS booked
                    FROM bookings
                    WHERE event_id = %s AND LOWER(status) != 'cancelled'
                    """,
                    (booking["event_id"],),
                )
                booked = int(cursor.fetchone()["booked"])
                available = int(booking["capacity"]) - booked
                if booking["quantity"] > available:
                    connection.rollback()
                    flash(
                        f"Cannot reactivate booking: only {max(0, available)} seat(s) left.",
                        "danger",
                    )
                    return redirect(url_for("admin"))

            cursor.execute(
                "UPDATE bookings SET status = %s WHERE booking_id = %s",
                (status, booking_id),
            )
            connection.commit()

        flash("Booking status updated successfully.", "success")

    except Exception:
        app.logger.exception("Booking status update error")
        flash("Unable to update booking status.", "danger")

    return redirect(url_for("admin"))


@app.route("/add-event", methods=["POST"])
@admin_required
def add_event():
    try:
        title, category, description, event_date, venue, price, capacity = validate_event_form(
            request.form, allow_past_date=False
        )

        with db_session() as (connection, cursor):
            cursor.execute(
                """
                INSERT INTO events
                (title, category, description, event_date, venue, price, capacity)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (title, category, description, event_date, venue, price, capacity),
            )
            connection.commit()

        flash("Event added successfully!", "success")

    except ValueError as error:
        flash(str(error), "danger")
    except Exception:
        app.logger.exception("Error adding event")
        flash("Unable to add event.", "danger")

    return redirect(url_for("admin"))


@app.route("/delete-event/<int:event_id>", methods=["POST"])
@admin_required
def delete_event(event_id):
    try:
        with db_session() as (connection, cursor):
            cursor.execute(
                "SELECT COUNT(*) FROM bookings WHERE event_id = %s",
                (event_id,),
            )
            booking_count = cursor.fetchone()[0]

            if booking_count > 0:
                flash(
                    "This event cannot be deleted because bookings exist for it.",
                    "danger",
                )
            else:
                cursor.execute("DELETE FROM events WHERE event_id = %s", (event_id,))
                connection.commit()
                if cursor.rowcount > 0:
                    flash("Event deleted successfully.", "success")
                else:
                    flash("Event not found.", "warning")

    except Exception:
        app.logger.exception("Delete event error")
        flash("Unable to delete event.", "danger")

    return redirect(url_for("admin"))


@app.route("/edit-event/<int:event_id>", methods=["GET", "POST"])
@admin_required
def edit_event(event_id):
    try:
        with db_session(dictionary=True) as (connection, cursor):
            if request.method == "POST":
                try:
                    title, category, description, event_date, venue, price, capacity = validate_event_form(
                        request.form, allow_past_date=True
                    )

                    cursor.execute(
                        """
                        SELECT COALESCE(SUM(quantity), 0) AS booked
                        FROM bookings
                        WHERE event_id = %s AND LOWER(status) != 'cancelled'
                        """,
                        (event_id,),
                    )
                    booked = int(cursor.fetchone()["booked"])

                    if capacity < booked:
                        raise ValueError(
                            f"Capacity cannot be less than active booked seats ({booked})."
                        )

                    cursor.execute(
                        """
                        UPDATE events
                        SET title=%s, category=%s, description=%s,
                            event_date=%s, venue=%s, price=%s, capacity=%s
                        WHERE event_id=%s
                        """,
                        (title, category, description, event_date, venue, price, capacity, event_id),
                    )
                    connection.commit()
                    flash("Event updated successfully!", "success")
                    return redirect(url_for("admin"))

                except ValueError as error:
                    flash(str(error), "danger")

            cursor.execute("SELECT * FROM events WHERE event_id = %s", (event_id,))
            event = cursor.fetchone()

            if event is None:
                flash("Event not found.", "danger")
                return redirect(url_for("admin"))

            return render_template("edit_event.html", event=event)

    except Exception:
        app.logger.exception("Edit event error")
        flash("Unable to edit event.", "danger")
        return redirect(url_for("admin"))


@app.route("/admin/messages/<int:message_id>/delete", methods=["POST"])
@admin_required
def delete_message(message_id):
    try:
        with db_session() as (connection, cursor):
            cursor.execute("DELETE FROM contact_messages WHERE message_id = %s", (message_id,))
            connection.commit()
            if cursor.rowcount > 0:
                flash("Contact message deleted.", "success")
            else:
                flash("Message not found.", "warning")
    except Exception:
        app.logger.exception("Delete contact message error")
        flash("Unable to delete message.", "danger")

    return redirect(url_for("admin"))


@app.route("/admin/logout")
@app.route("/admin-logout")
def admin_logout():
    session.pop("admin_id", None)
    session.pop("admin_username", None)
    flash("Admin logged out successfully.", "success")
    return redirect(url_for("admin_login"))


@app.route("/contact", methods=["GET", "POST"])
@app.route("/contact.html", methods=["GET", "POST"])
def contact():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        message = request.form.get("message", "").strip()

        if len(name) < 2 or len(name) > 100:
            flash("Name must be between 2 and 100 characters.", "danger")
            return redirect(url_for("contact"))

        if not EMAIL_REGEX.match(email) or len(email) > 100:
            flash("Please enter a valid email address.", "danger")
            return redirect(url_for("contact"))

        if len(message) < 10:
            flash("Message must contain at least 10 characters.", "danger")
            return redirect(url_for("contact"))

        try:
            with db_session() as (connection, cursor):
                cursor.execute(
                    "INSERT INTO contact_messages (name, email, message) VALUES (%s, %s, %s)",
                    (name, email, message),
                )
                connection.commit()

            flash("Your message has been sent! We'll get back to you soon.", "success")
            return redirect(url_for("contact"))

        except Exception:
            app.logger.exception("Contact form error")
            flash("Unable to send your message. Please try again.", "danger")

    return render_template("contact.html")


@app.route("/api/events")
def get_events():
    upcoming_only = request.args.get("upcoming") == "1"

    try:
        with db_session(dictionary=True) as (_, cursor):
            where_clause = "WHERE e.event_date >= CURDATE()" if upcoming_only else ""
            cursor.execute(
                f"""
                SELECT
                    e.event_id AS id,
                    e.title,
                    e.category,
                    e.description,
                    DATE_FORMAT(e.event_date, '%Y-%m-%d') AS date,
                    (e.event_date >= CURDATE()) AS is_upcoming,
                    e.venue,
                    e.price,
                    e.capacity,
                    COALESCE(SUM(CASE WHEN LOWER(b.status) != 'cancelled' THEN b.quantity ELSE 0 END), 0) AS booked_seats
                FROM events e
                LEFT JOIN bookings b ON e.event_id = b.event_id
                {where_clause}
                GROUP BY e.event_id
                ORDER BY e.event_date ASC
                """
            )
            events_list = [format_event_row(row) for row in cursor.fetchall()]

        return jsonify(events_list)

    except Exception:
        app.logger.exception("Error fetching events")
        return jsonify({"error": "Unable to fetch events"}), 500


@app.route("/api/events/<int:event_id>")
def get_event(event_id):
    try:
        with db_session(dictionary=True) as (_, cursor):
            cursor.execute(
                """
                SELECT
                    e.event_id AS id,
                    e.title,
                    e.category,
                    e.description,
                    DATE_FORMAT(e.event_date, '%Y-%m-%d') AS date,
                    (e.event_date >= CURDATE()) AS is_upcoming,
                    e.venue,
                    e.price,
                    e.capacity,
                    COALESCE(SUM(CASE WHEN LOWER(b.status) != 'cancelled' THEN b.quantity ELSE 0 END), 0) AS booked_seats
                FROM events e
                LEFT JOIN bookings b ON e.event_id = b.event_id
                WHERE e.event_id = %s
                GROUP BY e.event_id
                """,
                (event_id,),
            )
            event = cursor.fetchone()

        if event is None:
            return jsonify({"error": "Event not found"}), 404

        return jsonify(format_event_row(event))

    except Exception:
        app.logger.exception("Error fetching event")
        return jsonify({"error": "Unable to fetch event"}), 500


@app.errorhandler(403)
def forbidden(_error):
    flash("Your session expired or the security token was invalid. Please try again.", "warning")
    return redirect(request.referrer or url_for("home"))


@app.errorhandler(404)
def page_not_found(_error):
    return render_template("404.html"), 404


@app.errorhandler(500)
def internal_server_error(_error):
    return render_template("500.html"), 500


if __name__ == "__main__":
    debug_enabled = os.getenv("FLASK_DEBUG", "False").lower() == "true"
    app.run(debug=debug_enabled)
