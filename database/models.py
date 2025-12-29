"""Data models for the Home Library system."""

from dataclasses import dataclass, field
from typing import Optional, List
from datetime import datetime


def parse_datetime(val: Optional[str]) -> Optional[datetime]:
    """Robustly parse a datetime string, handling potential space instead of 'T'."""
    if not val:
        return None
    try:
        # Standardize to ISO 8601 by replacing space with T
        return datetime.fromisoformat(val.replace(' ', 'T'))
    except (ValueError, TypeError):
        return None


@dataclass
class Book:
    """Represents a book in the library."""
    title: str
    author: Optional[str] = None
    isbn: Optional[str] = None
    publication_year: Optional[int] = None
    genre: Optional[str] = None
    description: Optional[str] = None
    cover_image_path: Optional[str] = None
    format: str = 'Physical'  # 'Physical', 'Audiobook', 'E-Book'
    read_by: List[str] = field(default_factory=list)
    engagements: List['Engagement'] = field(default_factory=list)
    id: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def to_dict(self) -> dict:
        """Convert book to dictionary for JSON serialization."""
        return {
            'id': self.id,
            'title': self.title,
            'author': self.author,
            'isbn': self.isbn,
            'publication_year': self.publication_year,
            'genre': self.genre,
            'description': self.description,
            'cover_image_path': self.cover_image_path,
            'format': self.format,
            'read_by': self.read_by,
            'engagements': [e.to_dict() for e in self.engagements],
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }

    @staticmethod
    def from_db_row(row: any) -> 'Book':
        """Create a Book instance from a database row.
        
        Supports both sqlite3.Row (named access) and tuple (positional access).
        """
        # 1. Try named access (sqlite3.Row or dict)
        if hasattr(row, 'keys') or hasattr(row, '__getitem__') and not isinstance(row, tuple):
            try:
                # Use 'keys()' to safely check for column existence if it's a Row/dict
                keys = row.keys() if hasattr(row, 'keys') else []
                
                # Helper to safely get value by key
                def get_val(key, default=None):
                    try:
                        return row[key]
                    except (IndexError, KeyError):
                        return default

                return Book(
                    id=get_val('id'),
                    title=get_val('title'),
                    author=get_val('author'),
                    isbn=get_val('isbn'),
                    publication_year=get_val('publication_year'),
                    genre=get_val('genre'),
                    description=get_val('description'),
                    cover_image_path=get_val('cover_image_path'),
                    format=get_val('format') or 'Physical',
                    read_by=get_val('read_by', '').split(', ') if get_val('read_by') else [],
                    created_at=parse_datetime(get_val('created_at')),
                    updated_at=parse_datetime(get_val('updated_at')),
                )
            except (TypeError, AttributeError):
                # Fall through to positional logic if this fails
                pass

        # 2. Positional access (Legacy/Tuple)
        # Handle different schema versions based on column count and position
        if len(row) >= 12:
            # Ambiguity: Is format at index 8 (Schema V2) or index 11 (Schema V2-Migrated)?
            # We check the type or content. 'read_by' (index 8 in V2-Migrated) is usually comma-separated names or null.
            # 'format' (index 8 in V2) is 'Physical', 'Audiobook', etc.
            
            # Simple heuristic: If we assume the migration added 'format' at the end:
            # Index 11 is 'format'.
            # But if it was created from fresh schema.sql, Index 8 is 'format'.
            
            # Let's try to detect if we have the specific "format at end" case
            # In V2-migrated: 9=created_at, 10=updated_at, 11=format
            # In V2-original: 9=read_by, 10=created_at, 11=updated_at
            
            # Use the previous reading logic as fallback, but prefer named access which we are fixing upstream.
            # For now, we update the positional logic to match the OBSERVED behavior in the user's current DB (format at end).
             return Book(
                id=row[0],
                title=row[1],
                author=row[2],
                isbn=row[3],
                publication_year=row[4],
                genre=row[5],
                description=row[6],
                cover_image_path=row[7],
                # Assume this is the 'migrated' schema where format is last (index 11)
                # and read_by is at index 8
                read_by=row[8].split(', ') if row[8] else [],
                created_at=parse_datetime(row[9]),
                updated_at=parse_datetime(row[10]),
                format=row[11] if row[11] else 'Physical',
            )
        else:
            return Book(
                id=row[0],
                title=row[1],
                author=row[2],
                isbn=row[3],
                publication_year=row[4],
                genre=row[5],
                description=row[6],
                cover_image_path=row[7],
                read_by=row[8].split(', ') if row[8] else [],
                created_at=parse_datetime(row[9]),
                updated_at=parse_datetime(row[10]),
                format='Physical', # Default for old schema
            )


@dataclass
class Location:
    """Represents a physical location in the house."""
    room: str
    bookshelf_number: Optional[int] = None
    shelf_number: Optional[int] = None
    position: Optional[int] = None
    notes: Optional[str] = None
    id: Optional[int] = None
    created_at: Optional[datetime] = None

    def to_dict(self) -> dict:
        """Convert location to dictionary for JSON serialization."""
        return {
            'id': self.id,
            'room': self.room,
            'bookshelf_number': self.bookshelf_number,
            'shelf_number': self.shelf_number,
            'position': self.position,
            'notes': self.notes,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }

    @staticmethod
    def from_db_row(row: tuple) -> 'Location':
        """Create a Location instance from a database row."""
        return Location(
            id=row[0],
            room=row[1],
            bookshelf_number=row[2],
            shelf_number=row[3],
            position=row[4],
            notes=row[5],
            created_at=parse_datetime(row[6]),
        )

    def get_full_location(self) -> str:
        """Get a human-readable full location string."""
        parts = [self.room]
        if self.bookshelf_number is not None:
            parts.append(f"Bookshelf {self.bookshelf_number}")
        if self.shelf_number is not None:
            parts.append(f"Shelf {self.shelf_number}")
        if self.position is not None:
            parts.append(f"Position {self.position}")
        return " → ".join(parts)


@dataclass
class BookLocation:
    """Represents the relationship between a book and its location."""
    book_id: int
    location_id: int
    quantity: int = 1
    id: Optional[int] = None
    added_at: Optional[datetime] = None

    def to_dict(self) -> dict:
        """Convert book location to dictionary for JSON serialization."""
        return {
            'id': self.id,
            'book_id': self.book_id,
            'location_id': self.location_id,
            'quantity': self.quantity,
            'added_at': self.added_at.isoformat() if self.added_at else None,
        }

    @staticmethod
    def from_db_row(row: tuple) -> 'BookLocation':
        """Create a BookLocation instance from a database row."""
        return BookLocation(
            id=row[0],
            book_id=row[1],
            location_id=row[2],
            quantity=row[3],
            added_at=parse_datetime(row[4]),
        )


@dataclass
class Engagement:
    """Represents an engagement with a book (reading, borrowing, etc.)."""
    book_id: int
    person_name: str
    type: str  # 'READ', 'BORROWED', 'GIFTED', 'WISH_LIST'
    rating: Optional[int] = None
    comment: Optional[str] = None
    date: Optional[datetime] = None
    id: Optional[int] = None
    created_at: Optional[datetime] = None

    def to_dict(self) -> dict:
        """Convert engagement to dictionary for JSON serialization."""
        return {
            'id': self.id,
            'book_id': self.book_id,
            'person_name': self.person_name,
            'type': self.type,
            'rating': self.rating,
            'comment': self.comment,
            'date': self.date.isoformat() if self.date else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }

    @staticmethod
    def from_db_row(row: tuple) -> 'Engagement':
        """Create an Engagement instance from a database row."""
        return Engagement(
            id=row[0],
            book_id=row[1],
            person_name=row[2],
            type=row[3],
            rating=row[4],
            comment=row[5],
            date=parse_datetime(row[6]),
            created_at=parse_datetime(row[7]),
        )
