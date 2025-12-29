"""Database manager for the Home Library system."""

import sqlite3
from pathlib import Path
from typing import List, Optional, Tuple
from contextlib import contextmanager

from .models import Book, Location, BookLocation, Engagement


class DatabaseManager:
    """Manages all database operations for the Home Library."""

    def __init__(self, db_path: str = "library.db"):
        """Initialize the database manager.
        
        Args:
            db_path: Path to the SQLite database file
        """
        self.db_path = db_path
        self.schema_path = Path(__file__).parent / "schema.sql"

    @contextmanager
    def get_connection(self):
        """Context manager for database connections."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def initialize_database(self):
        """Initialize the database with the schema."""
        with open(self.schema_path, 'r') as f:
            schema = f.read()
        
        with self.get_connection() as conn:
            conn.executescript(schema)
            # Migration: Ensure format column exists
            try:
                conn.execute("ALTER TABLE books ADD COLUMN format TEXT DEFAULT 'Physical'")
            except sqlite3.OperationalError:
                pass # Column already exists

    # ==================== Book Operations ====================

    def add_book(self, book: Book) -> int:
        """Add a new book to the database.
        
        Args:
            book: Book object to add
            
        Returns:
            ID of the newly created book
        """
        with self.get_connection() as conn:
            cursor = conn.execute(
                """
                INSERT INTO books (title, author, isbn, publication_year, genre, 
                                 description, cover_image_path, format, read_by)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    book.title,
                    book.author,
                    book.isbn,
                    book.publication_year,
                    book.genre,
                    book.description,
                    book.cover_image_path,
                    book.format,
                    ', '.join(book.read_by) if book.read_by else None,
                )
            )
            return cursor.lastrowid

    def get_book(self, book_id: int) -> Optional[Book]:
        """Get a book by ID.
        
        Args:
            book_id: ID of the book to retrieve
            
        Returns:
            Book object or None if not found
        """
        with self.get_connection() as conn:
            cursor = conn.execute(
                "SELECT * FROM books WHERE id = ?",
                (book_id,)
            )
            row = cursor.fetchone()
            return Book.from_db_row(row) if row else None

    def get_all_books(self, limit: Optional[int] = None, offset: int = 0) -> List[Book]:
        """Get all books from the database.
        
        Args:
            limit: Maximum number of books to return
            offset: Number of books to skip
            
        Returns:
            List of Book objects
        """
        query = "SELECT * FROM books ORDER BY title"
        if limit:
            query += f" LIMIT {limit} OFFSET {offset}"
        
        with self.get_connection() as conn:
            cursor = conn.execute(query)
            return [Book.from_db_row(row) for row in cursor.fetchall()]

    def update_book(self, book_id: int, book: Book) -> bool:
        """Update an existing book.
        
        Args:
            book_id: ID of the book to update
            book: Book object with updated data
            
        Returns:
            True if successful, False otherwise
        """
        with self.get_connection() as conn:
            cursor = conn.execute(
                """
                UPDATE books 
                SET title = ?, author = ?, isbn = ?, publication_year = ?, 
                    genre = ?, description = ?, cover_image_path = ?, format = ?, read_by = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (
                    book.title,
                    book.author,
                    book.isbn,
                    book.publication_year,
                    book.genre,
                    book.description,
                    book.cover_image_path,
                    book.format,
                    ', '.join(book.read_by) if book.read_by else None,
                    book_id,
                )
            )
            return cursor.rowcount > 0

    def delete_book(self, book_id: int) -> bool:
        """Delete a book from the database.
        
        Args:
            book_id: ID of the book to delete
            
        Returns:
            True if successful, False otherwise
        """
        with self.get_connection() as conn:
            cursor = conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
            return cursor.rowcount > 0

    def search_books(self, query: str) -> List[Book]:
        """Search across books, locations, and engagements."""
        search_pattern = f"%{query}%"
        with self.get_connection() as conn:
            # Multi-pronged search to include locations and readers
            cursor = conn.execute(
                """
                SELECT DISTINCT b.* 
                FROM books b
                LEFT JOIN book_locations bl ON b.id = bl.book_id
                LEFT JOIN locations l ON bl.location_id = l.id
                LEFT JOIN engagements e ON b.id = e.book_id
                WHERE b.title LIKE ? 
                   OR b.author LIKE ? 
                   OR b.isbn LIKE ? 
                   OR b.genre LIKE ?
                   OR b.description LIKE ?
                   OR l.room LIKE ?
                   OR e.person_name LIKE ?
                ORDER BY b.title
                """,
                (search_pattern,) * 7
            )
            return [Book.from_db_row(row) for row in cursor.fetchall()]

    # ==================== Location Operations ====================

    def add_location(self, location: Location) -> int:
        """Add a new location to the database.
        
        Args:
            location: Location object to add
            
        Returns:
            ID of the newly created location
        """
        with self.get_connection() as conn:
            cursor = conn.execute(
                """
                INSERT INTO locations (room, bookshelf_number, shelf_number, position, notes)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    location.room,
                    location.bookshelf_number,
                    location.shelf_number,
                    location.position,
                    location.notes,
                )
            )
            return cursor.lastrowid

    def get_location(self, location_id: int) -> Optional[Location]:
        """Get a location by ID.
        
        Args:
            location_id: ID of the location to retrieve
            
        Returns:
            Location object or None if not found
        """
        with self.get_connection() as conn:
            cursor = conn.execute(
                "SELECT * FROM locations WHERE id = ?",
                (location_id,)
            )
            row = cursor.fetchone()
            return Location.from_db_row(tuple(row)) if row else None

    def get_all_locations(self) -> List[Location]:
        """Get all locations from the database.
        
        Returns:
            List of Location objects
        """
        with self.get_connection() as conn:
            cursor = conn.execute(
                "SELECT * FROM locations ORDER BY room, bookshelf_number, shelf_number, position"
            )
            return [Location.from_db_row(tuple(row)) for row in cursor.fetchall()]

    def get_or_create_location(self, location: Location) -> int:
        """Get existing location ID or create a new one.
        
        Args:
            location: Location object
            
        Returns:
            ID of the location
        """
        with self.get_connection() as conn:
            # Try to find existing location
            cursor = conn.execute(
                """
                SELECT id FROM locations 
                WHERE room = ? AND bookshelf_number IS ? AND shelf_number IS ? AND position IS ?
                """,
                (location.room, location.bookshelf_number, location.shelf_number, location.position)
            )
            row = cursor.fetchone()
            if row:
                return row[0]
            
            # Create new location
            return self.add_location(location)

    # ==================== Book-Location Operations ====================

    def assign_book_to_location(self, book_id: int, location_id: int, quantity: int = 1) -> int:
        """Assign a book to a location.
        
        Args:
            book_id: ID of the book
            location_id: ID of the location
            quantity: Number of copies at this location
            
        Returns:
            ID of the book-location relationship
        """
        with self.get_connection() as conn:
            cursor = conn.execute(
                """
                INSERT OR REPLACE INTO book_locations (book_id, location_id, quantity)
                VALUES (?, ?, ?)
                """,
                (book_id, location_id, quantity)
            )
            return cursor.lastrowid

    def get_book_locations(self, book_id: int) -> List[Tuple[Location, int]]:
        """Get all locations for a book.
        
        Args:
            book_id: ID of the book
            
        Returns:
            List of tuples (Location, quantity)
        """
        with self.get_connection() as conn:
            cursor = conn.execute(
                """
                SELECT l.*, bl.quantity
                FROM locations l
                JOIN book_locations bl ON l.id = bl.location_id
                WHERE bl.book_id = ?
                """,
                (book_id,)
            )
            return [
                (Location.from_db_row(tuple(row[:7])), row[7])
                for row in cursor.fetchall()
            ]

    def get_books_at_location(self, location_id: int) -> List[Book]:
        """Get all books at a specific location.
        
        Args:
            location_id: ID of the location
            
        Returns:
            List of Book objects
        """
        with self.get_connection() as conn:
            cursor = conn.execute(
                """
                SELECT b.*
                FROM books b
                JOIN book_locations bl ON b.id = bl.book_id
                WHERE bl.location_id = ?
                ORDER BY b.title
                """,
                (location_id,)
            )
            return [Book.from_db_row(tuple(row)) for row in cursor.fetchall()]

    def remove_book_from_location(self, book_id: int, location_id: int) -> bool:
        """Remove a book from a location.
        
        Args:
            book_id: ID of the book
            location_id: ID of the location
            
        Returns:
            True if successful, False otherwise
        """
        with self.get_connection() as conn:
            cursor = conn.execute(
                "DELETE FROM book_locations WHERE book_id = ? AND location_id = ?",
                (book_id, location_id)
            )
            return cursor.rowcount > 0

    # ==================== Metadata Operations ====================

    def add_metadata(self, book_id: int, key: str, value: str) -> int:
        """Add metadata for a book.
        
        Args:
            book_id: ID of the book
            key: Metadata key
            value: Metadata value
            
        Returns:
            ID of the metadata entry
        """
        with self.get_connection() as conn:
            cursor = conn.execute(
                """
                INSERT OR REPLACE INTO metadata (book_id, key, value)
                VALUES (?, ?, ?)
                """,
                (book_id, key, value)
            )
            return cursor.lastrowid

    def get_metadata(self, book_id: int) -> dict:
        """Get all metadata for a book.
        
        Args:
            book_id: ID of the book
            
        Returns:
            Dictionary of metadata key-value pairs
        """
        with self.get_connection() as conn:
            cursor = conn.execute(
                "SELECT key, value FROM metadata WHERE book_id = ?",
                (book_id,)
            )
            return {row['key']: row['value'] for row in cursor.fetchall()}

    # ==================== Engagement Operations ====================

    def add_engagement(self, engagement: Engagement) -> int:
        """Add a new engagement with a book.
        
        Args:
            engagement: Engagement object to add
            
        Returns:
            ID of the newly created engagement
        """
        with self.get_connection() as conn:
            cursor = conn.execute(
                """
                INSERT INTO engagements (book_id, person_name, type, rating, comment, date)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    engagement.book_id,
                    engagement.person_name,
                    engagement.type,
                    engagement.rating,
                    engagement.comment,
                    engagement.date.isoformat() if engagement.date else None,
                )
            )
            return cursor.lastrowid

    def get_book_engagements(self, book_id: int) -> List[Engagement]:
        """Get all engagements for a book.
        
        Args:
            book_id: ID of the book
            
        Returns:
            List of Engagement objects
        """
        with self.get_connection() as conn:
            cursor = conn.execute(
                "SELECT * FROM engagements WHERE book_id = ? ORDER BY date DESC",
                (book_id,)
            )
            return [Engagement.from_db_row(tuple(row)) for row in cursor.fetchall()]

    def delete_engagement(self, engagement_id: int) -> bool:
        """Delete an engagement entry.
        
        Args:
            engagement_id: ID of the engagement to delete
            
        Returns:
            True if successful, False otherwise
        """
        with self.get_connection() as conn:
            cursor = conn.execute("DELETE FROM engagements WHERE id = ?", (engagement_id,))
            return cursor.rowcount > 0
