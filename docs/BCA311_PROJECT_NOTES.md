# BCA 311* Project Documentation Reference (EventEase)

Use these verified diagrams, tables, and test cases from the actual EventEase codebase when preparing your Synopsis and Final Project Report (Chapters 1–6).

---

## 1. Entity Relationship Diagram (ERD) — Chapter 3.2.1

```mermaid
erDiagram
    USERS ||--o{ BOOKINGS : places
    EVENTS ||--o{ BOOKINGS : receives
    EVENTS ||--o{ EVENT_WINNERS : announces

    USERS {
        int user_id PK
        varchar full_name
        varchar email UK
        varchar password
        timestamp created_at
    }

    ADMINS {
        int admin_id PK
        varchar username UK
        varchar email UK
        varchar password
        timestamp created_at
    }

    EVENTS {
        int event_id PK
        varchar title
        varchar category
        text description
        date event_date
        varchar venue
        decimal price
        int capacity
        timestamp created_at
    }

    BOOKINGS {
        int booking_id PK
        int user_id FK
        int event_id FK
        timestamp booking_date
        int quantity
        varchar status
    }

    CONTACT_MESSAGES {
        int message_id PK
        varchar name
        varchar email
        text message
        timestamp submitted_at
    }

    EVENT_WINNERS {
        int winner_id PK
        int event_id FK
        varchar winner_name
        varchar team_or_department
        varchar position
        varchar score_or_metric
        varchar prize
        text remarks
        timestamp announced_at
    }
```

---

## 2. Data Flow Diagram (Level 0 & Level 1) — Chapter 3.2.2

```mermaid
flowchart LR
    U[Registered User / Visitor] -->|Browse, Register, Book, Contact| S((EventEase Web App))
    A[Administrator] -->|Manage Events, Bookings, Inquiries| S
    S -->|Read / Write Records| DB[(MySQL: event_management)]
    S -->|JSON API & HTML Views| U
    S -->|KPIs, Tables & Status Feedback| A
```

---

## 3. Menu Flow Diagram — Annexure A-1

```mermaid
flowchart TD
    Home["Home (/)"] --> Events["Explore Events (/events)"]
    Home --> Contact["Contact Us (/contact)"]
    Home --> Login["User Login (/login)"]
    Home --> Register["Register (/register)"]
    Home --> AdminLogin["Admin Login (/admin/login)"]

    Events --> EventDetails["Event Details (/events/<id>)"]
    EventDetails -->|Authenticated POST| BookEvent["Book Event -> Dashboard"]
    Login --> Dashboard["User Dashboard (/dashboard)"]
    Dashboard --> ETicket["Digital E-Ticket Modal"]
    Dashboard --> CancelBooking["Cancel Booking"]

    AdminLogin --> AdminPanel["Admin Control Center (/admin)"]
    AdminPanel --> AddEvent["Add Event Modal"]
    AdminPanel --> EditEvent["Edit Event (/edit-event/<id>)"]
    AdminPanel --> DeleteEvent["Delete Event"]
    AdminPanel --> UpdateBooking["Update Booking Status"]
    AdminPanel --> Inquiries["View / Delete Inquiries"]
```

---

## 4. Data Dictionary — Annexure A-4

| Table | Column | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- | :--- |
| `users` | `user_id` | `INT` | `PRIMARY KEY, AUTO_INCREMENT` | Unique user identifier |
| `users` | `full_name` | `VARCHAR(100)` | `NOT NULL` | User full name |
| `users` | `email` | `VARCHAR(100)` | `NOT NULL, UNIQUE` | User login email |
| `users` | `password` | `VARCHAR(255)` | `NOT NULL` | Werkzeug salted password hash |
| `admins` | `admin_id` | `INT` | `PRIMARY KEY, AUTO_INCREMENT` | Unique administrator ID |
| `admins` | `username` | `VARCHAR(50)` | `NOT NULL, UNIQUE` | Admin login username |
| `admins` | `email` | `VARCHAR(100)` | `NOT NULL, UNIQUE` | Admin email |
| `admins` | `password` | `VARCHAR(255)` | `NOT NULL` | Salted password hash |
| `events` | `event_id` | `INT` | `PRIMARY KEY, AUTO_INCREMENT` | Unique event ID |
| `events` | `title` | `VARCHAR(150)` | `NOT NULL` | Event title |
| `events` | `category` | `VARCHAR(50)` | `NOT NULL` | Music, Workshop, Sports, Art, Technology, Other |
| `events` | `description` | `TEXT` | `NULL` | Full event description |
| `events` | `event_date` | `DATE` | `NOT NULL` | Scheduled event date |
| `events` | `venue` | `VARCHAR(150)` | `NOT NULL` | Event location |
| `events` | `price` | `DECIMAL(10,2)` | `NOT NULL, DEFAULT 0.00` | Ticket price in INR (`0.00` = Free) |
| `events` | `capacity` | `INT` | `NOT NULL, DEFAULT 100` | Total seats available |
| `bookings` | `booking_id` | `INT` | `PRIMARY KEY, AUTO_INCREMENT` | Unique booking ID |
| `bookings` | `user_id` | `INT` | `FOREIGN KEY -> users(user_id)` | Booking owner |
| `bookings` | `event_id` | `INT` | `FOREIGN KEY -> events(event_id)` | Booked event |
| `bookings` | `booking_date` | `TIMESTAMP` | `DEFAULT CURRENT_TIMESTAMP` | Booking timestamp |
| `bookings` | `quantity` | `INT` | `NOT NULL, DEFAULT 1` | Seats booked (1–10) |
| `bookings` | `status` | `VARCHAR(30)` | `DEFAULT 'Pending'` | `Pending`, `Confirmed`, or `Cancelled` |
| `contact_messages` | `message_id` | `INT` | `PRIMARY KEY, AUTO_INCREMENT` | Unique inquiry ID |
| `contact_messages` | `name` | `VARCHAR(100)` | `NOT NULL` | Sender name |
| `contact_messages` | `email` | `VARCHAR(100)` | `NOT NULL` | Sender email |
| `contact_messages` | `message` | `TEXT` | `NOT NULL` | Inquiry body |
| `contact_messages` | `submitted_at` | `TIMESTAMP` | `DEFAULT CURRENT_TIMESTAMP` | Submission timestamp |

---

## 5. Software & Hardware Specifications — Chapter 2.3 & 5.2

- **Backend**: Python 3.13, Flask 3.1.3, Werkzeug 3.1.9, python-dotenv 1.2.4, Matplotlib 3.11.2 (for dynamic analytics charts)
- **Database**: MySQL 8.x (`mysql-connector-python` 26.10.0)
- **Frontend**: HTML5, CSS3, Bootstrap 5.3.3, Bootstrap Icons 1.11.3, Vanilla JavaScript (ES6+)
- **Testing**: Python `unittest` & `unittest.mock` (`tests/test_app.py`)

---

## 6. Test Cases Table — Chapter 4.2 & Annexure A-5

| Test ID | Module | Test Scenario | Input / Action | Expected Result | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `TC-01` | Navigation | Home & Catalog Routes | `GET /`, `/events`, `/events/1` | HTTP 200 and modern UI renders | Pass |
| `TC-02` | Auth Guard | Unauthenticated dashboard/admin access | `GET /dashboard`, `GET /admin` | Redirects to login page (HTTP 302) | Pass |
| `TC-03` | Security | POST without CSRF token | `POST /contact` without `csrf_token` | Request blocked, no DB insert | Pass |
| `TC-04` | Validation | Add event with past date | `event_date` = yesterday | Raises `ValueError`, event rejected | Pass |
| `TC-05` | Validation | Add event with invalid category | `category` = `InvalidCat` | Raises `ValueError`, event rejected | Pass |
| `TC-06` | Booking | Overbooking attempt | Book `5` seats when `2` available | Transaction rolled back, warning flashed | Pass |
| `TC-07` | Booking | Valid seat reservation | Book `2` seats when `40` available | Transaction committed, redirects to `/dashboard` | Pass |
| `TC-08` | API | Events JSON availability | `GET /api/events` | Returns `available_seats = capacity - booked_seats` | Pass |
