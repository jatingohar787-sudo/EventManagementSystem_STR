# EventEase — Event Management & Seat Booking System

A modern, full-stack web application for discovering campus and community events, reserving seats with overbooking protection, generating printable digital E-Tickets, showcasing competitive event winners, and viewing dynamic Python analytics charts.

Built for **BCA 311\* (Summer Training / Minor Project)** using **Python (Flask)**, **Matplotlib**, **MySQL**, **Bootstrap 5**, and **Vanilla JavaScript**.

---

## Key Features

### Public & User Features
- **Responsive Modern UI**: Clean Indigo/Slate design system with Bootstrap 5, Bootstrap Icons, and Google Fonts (`Plus Jakarta Sans` & `Inter`).
- **Live Event Catalog (`/events`)**: Real-time search by title/venue/keyword, category filter chips (`Music`, `Workshop`, `Sports`, `Art`, `Technology`, `Other`), price/date/seat sorting, and upcoming-only toggle.
- **Event Details, Venue Map & Static Payment Gateway (`/events/<id>`)**: Progress bar showing remaining capacity, embedded Google Map + external map link, live total payable calculation, and simulated Card/UPI/Net Banking checkout modal for paid events.
- **Competitive Event Winners (`/winners`)**: Hall of Fame page showcasing podium winners (`1st Place`, `2nd Place`, `3rd Place`, `Runner-Up`, `Special Mention`), scores, prizes, and judge remarks with event/category filters.
- **User Authentication (`/register`, `/login`)**: Password hashing via `werkzeug.security`, show/hide password toggles, safe `?next=` redirect support, and session management.
- **User Dashboard (`/dashboard`)**: KPI summary cards, **dynamic Matplotlib analytics charts** (tickets by category & booking status breakdown), booking history table, **Digital E-Ticket Pass modal** with print support, and self-service booking cancellation.
- **Contact & Support (`/contact`)**: Validated inquiry form saved directly to MySQL (`contact_messages`).

### Administrator Features (`/admin`)
- **KPI Overview & Visual Analytics**: Live totals plus **dynamic Matplotlib charts** for seat occupancy by event, category demand, confirmed revenue by event, and booking status distribution.
- **Events CRUD**: Create, edit, and delete events with seat-occupancy progress bars and booking integrity checks.
- **Bookings Management**: Search/filter customer bookings and update booking status (`Pending`, `Confirmed`, `Cancelled`) with capacity checks.
- **Winners Management**: Publish and remove competitive event winners from the Admin Control Center.
- **Inquiries Inbox**: View and manage messages submitted through the contact form.

### Security & Engineering Highlights
- **CSRF Protection**: Per-session token validation on all `POST` endpoints.
- **Concurrency-Safe Seat Locking**: `SELECT ... FOR UPDATE` row-level locking inside database transactions prevents simultaneous overbooking.
- **Parameterized SQL Queries**: All MySQL queries use `%s` placeholders to prevent SQL injection.
- **Custom Error Pages**: Branded `404` and `500` views.

---

## Project Structure

```text
EventManagementSystem/
├── app.py                     # Main Flask application, routes, CSRF & auth decorators
├── charts.py                  # Dynamic Matplotlib chart generators (Admin & User dashboards)
├── db.py                      # MySQL connection helper using environment variables
├── create_admin.py            # CLI script to create an administrator account
├── test_db.py                 # Quick MySQL connectivity check script
├── requirements.txt           # Pinned Python dependencies
├── database/
│   └── schema.sql             # MySQL database schema and sample data
├── docs/
│   └── BCA311_PROJECT_NOTES.md # ERD, DFD, Data Dictionary & Test Cases for report
├── tests/
│   └── test_app.py            # Automated unit & integration tests
├── static/
│   ├── css/style.css          # Custom modern theme styles, podium cards & print rules
│   └── js/app.js              # Event catalog, venue map, static payment gateway & modals
└── templates/
    ├── base.html              # Shared layout, navbar, flash alerts & footer
    ├── index.html             # Landing page with hero, stats & featured events
    ├── events.html            # Searchable & filterable events directory
    ├── event_details.html     # Event details, venue map & payment gateway modal
    ├── winners.html           # Competitive event winners Hall of Fame
    ├── login.html             # User login page
    ├── register.html          # User registration page
    ├── dashboard.html         # User dashboard, Matplotlib charts & E-ticket modal
    ├── contact.html           # Contact inquiry page
    ├── admin_login.html       # Admin login page
    ├── admin.html             # Admin Control Center (Charts, Events, Bookings, Winners, Inquiries)
    ├── edit_event.html        # Edit event form
    ├── 404.html               # Custom 404 error page
    └── 500.html               # Custom 500 error page
```

---

## Setup & Installation

1. **Create and activate a virtual environment**:
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

2. **Configure environment variables** in `.env`:
   ```env
   SECRET_KEY=your-secret-key
   DB_HOST=localhost
   DB_PORT=3306
   DB_USER=root
   DB_PASSWORD=your-mysql-password
   DB_NAME=event_management
   FLASK_DEBUG=True
   ```

3. **Initialize the MySQL database**:
   Run `database/schema.sql` in MySQL Workbench or the MySQL CLI.

4. **Create an Admin user**:
   ```powershell
   python create_admin.py
   ```

5. **Run the application**:
   ```powershell
   .\venv\Scripts\python.exe app.py
   ```
   Open `http://127.0.0.1:5000` in your browser.

6. **Run automated tests**:
   ```powershell
   .\venv\Scripts\python.exe -m unittest discover -s tests -v
   ```
