CREATE TABLE IF NOT EXISTS properties (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT    NOT NULL UNIQUE,
    address     TEXT    NOT NULL DEFAULT '',
    notes       TEXT    NOT NULL DEFAULT '',
    created_at  TEXT    NOT NULL DEFAULT (datetime('now')),
    updated_at  TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS rooms (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    property_id   INTEGER NOT NULL REFERENCES properties(id) ON DELETE CASCADE,
    name          TEXT    NOT NULL,
    nightly_rate  REAL    NOT NULL DEFAULT 35.00,
    is_active     INTEGER NOT NULL DEFAULT 1,
    created_at    TEXT    NOT NULL DEFAULT (datetime('now')),
    updated_at    TEXT    NOT NULL DEFAULT (datetime('now')),
    UNIQUE(property_id, name)
);

CREATE TABLE IF NOT EXISTS guests (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT    NOT NULL,
    phone       TEXT    NOT NULL DEFAULT '',
    email       TEXT    NOT NULL DEFAULT '',
    notes       TEXT    NOT NULL DEFAULT '',
    created_at  TEXT    NOT NULL DEFAULT (datetime('now')),
    updated_at  TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS bookings (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    guest_id          INTEGER NOT NULL REFERENCES guests(id) ON DELETE RESTRICT,
    room_id           INTEGER NOT NULL REFERENCES rooms(id)  ON DELETE RESTRICT,
    check_in          TEXT    NOT NULL,
    check_out         TEXT    NOT NULL,
    cost              REAL    NOT NULL,
    payment_received  INTEGER NOT NULL DEFAULT 0,
    notes             TEXT    NOT NULL DEFAULT '',
    created_at        TEXT    NOT NULL DEFAULT (datetime('now')),
    updated_at        TEXT    NOT NULL DEFAULT (datetime('now')),
    CHECK (check_out > check_in)
);

CREATE INDEX IF NOT EXISTS idx_rooms_property     ON rooms(property_id);
CREATE INDEX IF NOT EXISTS idx_bookings_room       ON bookings(room_id);
CREATE INDEX IF NOT EXISTS idx_bookings_guest      ON bookings(guest_id);
CREATE INDEX IF NOT EXISTS idx_bookings_room_dates ON bookings(room_id, check_in, check_out);

-- Seed: 5 placeholder properties, 3 placeholder rooms each. Fully renamable/
-- extendable later via the UI. INSERT OR IGNORE keeps `flask init-db` safe to
-- re-run against an existing database without duplicating seed rows.
INSERT OR IGNORE INTO properties (id, name) VALUES
    (1, 'Property A'), (2, 'Property B'), (3, 'Property C'),
    (4, 'Property D'), (5, 'Property E');

INSERT OR IGNORE INTO rooms (property_id, name, nightly_rate) VALUES
    (1, 'Room 1', 35.00), (1, 'Room 2', 35.00), (1, 'Room 3', 35.00),
    (2, 'Room 1', 35.00), (2, 'Room 2', 35.00), (2, 'Room 3', 35.00),
    (3, 'Room 1', 35.00), (3, 'Room 2', 35.00), (3, 'Room 3', 35.00),
    (4, 'Room 1', 35.00), (4, 'Room 2', 35.00), (4, 'Room 3', 35.00),
    (5, 'Room 1', 35.00), (5, 'Room 2', 35.00), (5, 'Room 3', 35.00);
