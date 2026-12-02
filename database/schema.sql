-- EventEase Database Schema (MySQL 8.0+)
-- Course: BCA 311* Summer Training / Minor Project

CREATE DATABASE IF NOT EXISTS event_management
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE event_management;

-- 1. Registered Users
CREATE TABLE IF NOT EXISTS users (
    user_id INT NOT NULL AUTO_INCREMENT,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(100) NOT NULL,
    password VARCHAR(255) NOT NULL,
    created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id),
    UNIQUE KEY uq_users_email (email)
) ENGINE=InnoDB;

-- 2. System Administrators
CREATE TABLE IF NOT EXISTS admins (
    admin_id INT NOT NULL AUTO_INCREMENT,
    username VARCHAR(50) NOT NULL,
    email VARCHAR(100) NOT NULL,
    password VARCHAR(255) NOT NULL,
    created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (admin_id),
    UNIQUE KEY uq_admins_username (username),
    UNIQUE KEY uq_admins_email (email)
) ENGINE=InnoDB;

-- 3. Events Catalog
CREATE TABLE IF NOT EXISTS events (
    event_id INT NOT NULL AUTO_INCREMENT,
    title VARCHAR(150) NOT NULL,
    category VARCHAR(50) NOT NULL,
    description TEXT,
    event_date DATE NOT NULL,
    venue VARCHAR(150) NOT NULL,
    price DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    capacity INT NOT NULL DEFAULT 100,
    created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (event_id),
    INDEX idx_events_date (event_date),
    INDEX idx_events_category (category)
) ENGINE=InnoDB;

-- 4. Event Bookings
CREATE TABLE IF NOT EXISTS bookings (
    booking_id INT NOT NULL AUTO_INCREMENT,
    user_id INT NOT NULL,
    event_id INT NOT NULL,
    booking_date TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
    quantity INT NOT NULL DEFAULT 1,
    status VARCHAR(30) NULL DEFAULT 'Pending',
    PRIMARY KEY (booking_id),
    INDEX idx_bookings_user (user_id),
    INDEX idx_bookings_event (event_id),
    CONSTRAINT bookings_ibfk_1 FOREIGN KEY (user_id) REFERENCES users (user_id) ON DELETE RESTRICT,
    CONSTRAINT bookings_ibfk_2 FOREIGN KEY (event_id) REFERENCES events (event_id) ON DELETE RESTRICT
) ENGINE=InnoDB;

-- 5. Contact Form Inquiries
CREATE TABLE IF NOT EXISTS contact_messages (
    message_id INT NOT NULL AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(100) NOT NULL,
    message TEXT NOT NULL,
    submitted_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (message_id)
) ENGINE=InnoDB;

-- 6. Competitive Event Winners
CREATE TABLE IF NOT EXISTS event_winners (
    winner_id INT NOT NULL AUTO_INCREMENT,
    event_id INT NOT NULL,
    winner_name VARCHAR(120) NOT NULL,
    team_or_department VARCHAR(120) NULL,
    position VARCHAR(40) NOT NULL,
    score_or_metric VARCHAR(100) NULL,
    prize VARCHAR(120) NULL,
    remarks TEXT NULL,
    announced_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (winner_id),
    INDEX idx_winners_event (event_id),
    CONSTRAINT fk_winners_event FOREIGN KEY (event_id) REFERENCES events (event_id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- Optional Sample Events (run once on a fresh database)
INSERT INTO events (title, category, description, event_date, venue, price, capacity)
VALUES
    ('Acoustic Evening', 'Music', 'Enjoy live acoustic performances by local campus and indie artists.', '2026-12-20', 'City Auditorium', 299.00, 100),
    ('Design Thinking Workshop', 'Workshop', 'A hands-on workshop covering ideation, rapid prototyping, and user empathy.', '2027-01-05', 'Creative Hub', 199.00, 100),
    ('City Football Cup', 'Sports', 'A friendly inter-college 7-a-side football knockout tournament.', '2027-01-12', 'Community Sports Ground', 150.00, 100),
    ('Art and Craft Fair', 'Art', 'Explore handmade art, pottery, prints, and student craft stalls.', '2027-01-18', 'Town Hall', 99.00, 100),
    ('Student Tech Meetup', 'Technology', 'Meet fellow developers, share project demos, and learn modern web stacks.', '2027-01-25', 'Innovation Centre', 0.00, 100),
    ('Indie Music Night', 'Music', 'Discover emerging indie bands performing under the open sky.', '2027-02-02', 'Open Air Stage', 249.00, 100);
