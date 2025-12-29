-- Home Library Database Schema

-- Books table: Core book information
CREATE TABLE IF NOT EXISTS books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    author TEXT,
    isbn TEXT,
    publication_year INTEGER,
    genre TEXT,
    description TEXT,
    cover_image_path TEXT,
    format TEXT DEFAULT 'Physical',
    read_by TEXT,  -- Comma-separated list of readers
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Locations table: Physical locations in the house
CREATE TABLE IF NOT EXISTS locations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    room TEXT NOT NULL,
    bookshelf_number INTEGER,
    shelf_number INTEGER,
    position INTEGER,
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(room, bookshelf_number, shelf_number, position)
);

-- Book-Location relationship: Links books to their physical locations
-- A book can be in multiple locations (e.g., multiple copies)
CREATE TABLE IF NOT EXISTS book_locations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id INTEGER NOT NULL,
    location_id INTEGER NOT NULL,
    quantity INTEGER DEFAULT 1,
    added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE CASCADE,
    FOREIGN KEY (location_id) REFERENCES locations(id) ON DELETE CASCADE,
    UNIQUE(book_id, location_id)
);

-- Metadata table: Flexible key-value storage for additional book details
-- This allows for future extensibility without schema changes
CREATE TABLE IF NOT EXISTS metadata (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id INTEGER NOT NULL,
    key TEXT NOT NULL,
    value TEXT,
    FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE CASCADE,
    UNIQUE(book_id, key)
);

-- Engagements table: Tracks activities like reading, rating, borrowing, etc.
CREATE TABLE IF NOT EXISTS engagements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id INTEGER NOT NULL,
    person_name TEXT NOT NULL,
    type TEXT NOT NULL, -- 'READ', 'BORROWED', 'GIFTED', 'WISH_LIST'
    rating INTEGER, -- 1-5
    comment TEXT,
    date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE CASCADE
);

-- Indexes for efficient searching
CREATE INDEX IF NOT EXISTS idx_books_title ON books(title);
CREATE INDEX IF NOT EXISTS idx_books_author ON books(author);
CREATE INDEX IF NOT EXISTS idx_books_isbn ON books(isbn);
CREATE INDEX IF NOT EXISTS idx_books_genre ON books(genre);
CREATE INDEX IF NOT EXISTS idx_locations_room ON locations(room);
CREATE INDEX IF NOT EXISTS idx_book_locations_book ON book_locations(book_id);
CREATE INDEX IF NOT EXISTS idx_book_locations_location ON book_locations(location_id);
CREATE INDEX IF NOT EXISTS idx_metadata_book ON metadata(book_id);
CREATE INDEX IF NOT EXISTS idx_engagements_book ON engagements(book_id);
CREATE INDEX IF NOT EXISTS idx_engagements_person ON engagements(person_name);
