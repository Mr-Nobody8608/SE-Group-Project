CREATE TABLE IF NOT EXISTS users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(60) NOT NULL UNIQUE,
    name VARCHAR(120) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    phone VARCHAR(25) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('PASSENGER', 'STAFF', 'ADMIN') NOT NULL DEFAULT 'PASSENGER',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS operators (
    operator_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    contact VARCHAR(120) NOT NULL,
    status ENUM('ACTIVE', 'INACTIVE') NOT NULL DEFAULT 'ACTIVE'
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS services (
    service_id INT AUTO_INCREMENT PRIMARY KEY,
    operator_id INT NOT NULL,
    source VARCHAR(100) NOT NULL,
    destination VARCHAR(100) NOT NULL,
    service_type VARCHAR(60) NOT NULL,
    FOREIGN KEY (operator_id) REFERENCES operators(operator_id),
    INDEX idx_route (source, destination)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS schedules (
    schedule_id INT AUTO_INCREMENT PRIMARY KEY,
    service_id INT NOT NULL,
    departure DATETIME NOT NULL,
    arrival DATETIME NOT NULL,
    base_fare INT NOT NULL,
    seats_total INT NOT NULL,
    status ENUM('ON_TIME', 'DELAYED', 'CANCELLED') NOT NULL DEFAULT 'ON_TIME',
    FOREIGN KEY (service_id) REFERENCES services(service_id),
    INDEX idx_departure (departure)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS seats (
    seat_id INT AUTO_INCREMENT PRIMARY KEY,
    schedule_id INT NOT NULL,
    seat_no VARCHAR(15) NOT NULL,
    class VARCHAR(40) NOT NULL DEFAULT 'Economy',
    status ENUM('AVAILABLE', 'LOCKED', 'BOOKED') NOT NULL DEFAULT 'AVAILABLE',
    locked_by_user_id INT NULL,
    locked_until DATETIME NULL,
    FOREIGN KEY (schedule_id) REFERENCES schedules(schedule_id),
    UNIQUE KEY uq_schedule_seat (schedule_id, seat_no)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS bookings (
    booking_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    schedule_id INT NOT NULL,
    seat_no VARCHAR(15) NOT NULL,
    passenger_count INT NOT NULL DEFAULT 1,
    status ENUM('PENDING_PAYMENT', 'CONFIRMED', 'CANCELLED', 'REFUND_PENDING') NOT NULL DEFAULT 'PENDING_PAYMENT',
    total_fare INT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id),
    FOREIGN KEY (schedule_id) REFERENCES schedules(schedule_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS payments (
    payment_id INT AUTO_INCREMENT PRIMARY KEY,
    booking_id INT NOT NULL,
    amount INT NOT NULL,
    method VARCHAR(40) NOT NULL DEFAULT 'GATEWAY',
    txn_ref VARCHAR(100) NOT NULL UNIQUE,
    status ENUM('INITIATED', 'VERIFIED', 'FAILED', 'REFUNDED') NOT NULL DEFAULT 'INITIATED',
    FOREIGN KEY (booking_id) REFERENCES bookings(booking_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS tickets (
    ticket_id INT AUTO_INCREMENT PRIMARY KEY,
    booking_id INT NOT NULL,
    e_ticket_no VARCHAR(60) NOT NULL UNIQUE,
    issued_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (booking_id) REFERENCES bookings(booking_id)
) ENGINE=InnoDB;
