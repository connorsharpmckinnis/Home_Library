"""FastAPI server for the Home Library system."""

from fastapi import FastAPI, HTTPException, Query, UploadFile, File
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import csv
import io
from pydantic import BaseModel
from typing import Optional, List
from pathlib import Path
import httpx

from database import DatabaseManager, Book, Location, Engagement
from datetime import datetime
import config

from fastapi.exceptions import RequestValidationError
from fastapi.requests import Request
from fastapi.responses import JSONResponse
import json

# Initialize database
db = DatabaseManager(str(config.DATABASE_PATH))
db.initialize_database()

# Initialize FastAPI app
app = FastAPI(title="Home Library API", version="1.0.0")

# Mount static files
static_dir = Path(__file__).parent / "static"
static_dir.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

# Google Books API Key
# Google Books API Key
GOOGLE_BOOKS_API_KEY = config.GOOGLE_BOOKS_API_KEY


# ==================== Pydantic Models ====================

class BookCreate(BaseModel):
    """Model for creating a new book."""
    title: str
    author: Optional[str] = None
    isbn: Optional[str] = None
    publication_year: Optional[int] = None
    genre: Optional[str] = None
    description: Optional[str] = None
    cover_image_path: Optional[str] = None
    format: str = 'Physical'


class BookUpdate(BaseModel):
    """Model for updating a book."""
    title: Optional[str] = None
    author: Optional[str] = None
    isbn: Optional[str] = None
    publication_year: Optional[int] = None
    genre: Optional[str] = None
    description: Optional[str] = None
    cover_image_path: Optional[str] = None
    format: Optional[str] = None


class LocationCreate(BaseModel):
    """Model for creating a new location."""
    room: str
    bookshelf_number: Optional[int] = None
    shelf_number: Optional[int] = None
    position: Optional[int] = None
    notes: Optional[str] = None


class BookLocationAssign(BaseModel):
    """Model for assigning a book to a location."""
    location_id: int
    quantity: int = 1


class EngagementCreate(BaseModel):
    """Model for creating a new engagement."""
    person_name: str
    type: str  # 'READ', 'BORROWED', 'GIFTED', 'WISH_LIST'
    rating: Optional[int] = None
    comment: Optional[str] = None
    date: Optional[str] = None  # ISO format string


# ==================== Root Endpoint ====================

@app.get("/")
async def read_root():
    """Serve the main HTML page."""
    html_file = Path(__file__).parent / "static" / "index.html"
    if html_file.exists():
        return FileResponse(html_file)
    return {"message": "Home Library API", "docs": "/docs"}


# ==================== Book Endpoints ====================

@app.get("/api/books")
async def get_books(
    limit: Optional[int] = Query(None, description="Maximum number of books to return"),
    offset: int = Query(0, description="Number of books to skip"),
    genre: Optional[str] = Query(None, description="Filter by genre")
):
    """Get all books with optional filtering."""
    books = db.get_all_books(limit=limit, offset=offset)
    
    # Filter by genre if specified
    if genre:
        books = [book for book in books if book.genre and genre.lower() in book.genre.lower()]
    
    # Include location information for each book
    result = []
    for book in books:
        book_dict = book.to_dict()
        locations = db.get_book_locations(book.id)
        book_dict['locations'] = [
            {
                'location': loc.to_dict(),
                'full_location': loc.get_full_location(),
                'quantity': qty
            }
            for loc, qty in locations
        ]
        
        # Add engagement information
        engagements = db.get_book_engagements(book.id)
        book_dict['engagements'] = [e.to_dict() for e in engagements]
        
        result.append(book_dict)
    
    return result


@app.get("/api/books/{book_id}")
async def get_book(book_id: int):
    """Get a specific book by ID."""
    book = db.get_book(book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    
    book_dict = book.to_dict()
    
    # Add location information
    locations = db.get_book_locations(book_id)
    book_dict['locations'] = [
        {
            'location': loc.to_dict(),
            'full_location': loc.get_full_location(),
            'quantity': qty
        }
        for loc, qty in locations
    ]
    
    # Add metadata
    book_dict['metadata'] = db.get_metadata(book_id)
    
    # Add engagement information
    engagements = db.get_book_engagements(book_id)
    book_dict['engagements'] = [e.to_dict() for e in engagements]
    
    return book_dict


@app.post("/api/books", status_code=201)
async def create_book(book_data: BookCreate):
    """Create a new book."""
    book = Book(
        title=book_data.title,
        author=book_data.author,
        isbn=book_data.isbn,
        publication_year=book_data.publication_year,
        genre=book_data.genre,
        description=book_data.description,
        cover_image_path=book_data.cover_image_path,
        format=book_data.format or 'Physical',
    )
    
    try:
        book_id = db.add_book(book)
        return {"id": book_id, "message": "Book created successfully"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/books/import")
async def import_books(file: UploadFile = File(...)):
    """Import books from a CSV file."""
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="Only CSV files are allowed")
    
    content = await file.read()
    string_io = io.StringIO(content.decode('utf-8'))
    reader = csv.DictReader(string_io)
    
    imported_count = 0
    errors = []
    
    for row in reader:
        try:
            # Map CSV columns to Book fields
            # Expecting headers like: title, author, isbn, year, genre, description, read_by
            # And potentially location fields: room, bookshelf, shelf, position
            
            def safe_int(val):
                if not val:
                    return None
                try:
                    return int(float(val)) # handles '2021.0' too
                except (ValueError, TypeError):
                    return None

            book = Book(
                title=row.get('title') or row.get('Title'),
                author=row.get('author') or row.get('Author'),
                isbn=row.get('isbn') or row.get('ISBN'),
                publication_year=safe_int(row.get('year') or row.get('Year') or row.get('publication_year')),
                genre=row.get('genre') or row.get('Genre'),
                description=row.get('description') or row.get('Description'),
            )
            
            book.format = row.get('format') or row.get('Format') or 'Physical'
            
            # Heuristic: if location is Audible, it's likely an audiobook
            room = row.get('room') or row.get('Room') or ""
            if 'audible' in room.lower() and book.format == 'Physical':
                book.format = 'Audiobook'
            if 'kindle' in room.lower() and book.format == 'Physical':
                book.format = 'E-Book'

            if not book.title:
                continue # Skip rows without a title
                
            book_id = db.add_book(book)
            
            # 1. Handle legacy read_by (comma-separated list of names)
            read_by_raw = row.get('read_by') or row.get('Read By')
            if read_by_raw:
                names = [s.strip() for s in read_by_raw.split(',') if s.strip()]
                for person in names:
                    engagement = Engagement(
                        book_id=book_id,
                        person_name=person,
                        type='READ',
                        comment='Imported from CSV (legacy)'
                    )
                    db.add_engagement(engagement)

            # 2. Handle structured engagements
            # Format: "Type|Person|Rating|Comment;Type|Person|Rating|Comment"
            # Example: "READ|Connor|5|Loved it;BORROWED|Elizabeth||Lent to sister"
            engagements_raw = row.get('engagements') or row.get('Engagements')
            if engagements_raw:
                entries = engagements_raw.split(';')
                for entry in entries:
                    if not entry.strip(): continue
                    parts = entry.split('|')
                    if len(parts) >= 2:
                        e_type = parts[0].strip().upper()
                        e_person = parts[1].strip()
                        e_rating = safe_int(parts[2]) if len(parts) > 2 else None
                        e_comment = parts[3].strip() if len(parts) > 3 else None
                        
                        engagement = Engagement(
                            book_id=book_id,
                            person_name=e_person,
                            type=e_type,
                            rating=e_rating,
                            comment=e_comment
                        )
                        db.add_engagement(engagement)
            
            # Handle location if provided
            room = row.get('room') or row.get('Room')
            if room:
                bookshelf_number = row.get('bookshelf_number') or row.get('Bookshelf')
                shelf_number = row.get('shelf_number') or row.get('Shelf')
                position = row.get('position') or row.get('Position')
                
                location = Location(
                    room=room,
                    bookshelf_number=safe_int(bookshelf_number),
                    shelf_number=safe_int(shelf_number),
                    position=safe_int(position)
                )
                
                location_id = db.get_or_create_location(location)
                db.assign_book_to_location(book_id, location_id, 1)
            
            imported_count += 1
        except Exception as e:
            errors.append(f"Row {reader.line_num}: {str(e)}")
    
    return {
        "message": f"Successfully imported {imported_count} books",
        "imported_count": imported_count,
        "errors": errors
    }


@app.put("/api/books/{book_id}")
async def update_book(book_id: int, book_data: BookUpdate):
    """Update an existing book."""
    existing_book = db.get_book(book_id)
    if not existing_book:
        raise HTTPException(status_code=404, detail="Book not found")
    
    # Update only provided fields
    if book_data.title is not None:
        existing_book.title = book_data.title
    if book_data.author is not None:
        existing_book.author = book_data.author
    if book_data.isbn is not None:
        existing_book.isbn = book_data.isbn
    if book_data.publication_year is not None:
        existing_book.publication_year = book_data.publication_year
    if book_data.genre is not None:
        existing_book.genre = book_data.genre
    if book_data.description is not None:
        existing_book.description = book_data.description
    if book_data.cover_image_path is not None:
        existing_book.cover_image_path = book_data.cover_image_path
    if book_data.format is not None:
        existing_book.format = book_data.format
    
    success = db.update_book(book_id, existing_book)
    if success:
        return {"message": "Book updated successfully"}
    raise HTTPException(status_code=500, detail="Failed to update book")


@app.delete("/api/books/{book_id}")
async def delete_book(book_id: int):
    """Delete a book."""
    success = db.delete_book(book_id)
    if success:
        return {"message": "Book deleted successfully"}
    raise HTTPException(status_code=404, detail="Book not found")


# ==================== Search Endpoint ====================

@app.get("/api/search")
async def search_books(q: str = Query(..., description="Search query")):
    """Search for books by title, author, ISBN, or genre."""
    books = db.search_books(q)
    
    # Include location information for each book
    result = []
    for book in books:
        book_dict = book.to_dict()
        locations = db.get_book_locations(book.id)
        book_dict['locations'] = [
            {
                'location': loc.to_dict(),
                'full_location': loc.get_full_location(),
                'quantity': qty
            }
            for loc, qty in locations
        ]
        
        # Add engagement information
        engagements = db.get_book_engagements(book.id)
        book_dict['engagements'] = [e.to_dict() for e in engagements]
        
        result.append(book_dict)
    
    return result


# ==================== Location Endpoints ====================

@app.get("/api/locations")
async def get_locations():
    """Get all locations."""
    locations = db.get_all_locations()
    
    # Group locations by room for easier navigation
    rooms = {}
    for loc in locations:
        room_name = loc.room
        if room_name not in rooms:
            rooms[room_name] = []
        rooms[room_name].append(loc.to_dict())
    
    return {
        "locations": [loc.to_dict() for loc in locations],
        "rooms": rooms
    }


@app.get("/api/locations/{location_id}")
async def get_location(location_id: int):
    """Get a specific location by ID."""
    location = db.get_location(location_id)
    if not location:
        raise HTTPException(status_code=404, detail="Location not found")
    return location.to_dict()


@app.get("/api/locations/{location_id}/books")
async def get_books_at_location(location_id: int):
    """Get all books at a specific location."""
    location = db.get_location(location_id)
    if not location:
        raise HTTPException(status_code=404, detail="Location not found")
    
    books = db.get_books_at_location(location_id)
    result_books = []
    for book in books:
        book_dict = book.to_dict()
        locations = db.get_book_locations(book.id)
        book_dict['locations'] = [
            {
                'location': loc.to_dict(),
                'full_location': loc.get_full_location(),
                'quantity': qty
            }
            for loc, qty in locations
        ]
        result_books.append(book_dict)
    
    return {
        "location": location.to_dict(),
        "full_location": location.get_full_location(),
        "books": result_books
    }


@app.post("/api/locations", status_code=201)
async def create_location(location_data: LocationCreate):
    """Create a new location."""
    location = Location(
        room=location_data.room,
        bookshelf_number=location_data.bookshelf_number,
        shelf_number=location_data.shelf_number,
        position=location_data.position,
        notes=location_data.notes,
    )
    
    try:
        location_id = db.get_or_create_location(location)
        return {"id": location_id, "message": "Location found or created successfully"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/books/{book_id}/assign-location")
async def assign_book_location(book_id: int, assignment: BookLocationAssign):
    """Assign a book to a location."""
    # Verify book exists
    book = db.get_book(book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    
    # Verify location exists
    location = db.get_location(assignment.location_id)
    if not location:
        raise HTTPException(status_code=404, detail="Location not found")
    
    try:
        db.assign_book_to_location(book_id, assignment.location_id, assignment.quantity)
        return {"message": "Book assigned to location successfully"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.delete("/api/books/{book_id}/locations/{location_id}")
async def remove_book_from_location(book_id: int, location_id: int):
    """Remove a book from a location."""
    success = db.remove_book_from_location(book_id, location_id)
    if success:
        return {"message": "Book removed from location successfully"}
    raise HTTPException(status_code=404, detail="Book-location relationship not found")


# ==================== Engagement Endpoints ====================

@app.post("/api/books/{book_id}/engagements", status_code=201)
async def add_book_engagement(book_id: int, engagement_data: EngagementCreate):
    """Add a new engagement for a book."""
    book = db.get_book(book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    
    engagement = Engagement(
        book_id=book_id,
        person_name=engagement_data.person_name,
        type=engagement_data.type,
        rating=engagement_data.rating,
        comment=engagement_data.comment,
        date=datetime.fromisoformat(engagement_data.date) if engagement_data.date else datetime.now()
    )
    
    try:
        engagement_id = db.add_engagement(engagement)
        return {"id": engagement_id, "message": "Engagement added successfully"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/books/{book_id}/engagements")
async def get_book_engagements(book_id: int):
    """Get all engagements for a book."""
    book = db.get_book(book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    
    engagements = db.get_book_engagements(book_id)
    return [e.to_dict() for e in engagements]


@app.delete("/api/engagements/{engagement_id}")
async def delete_engagement(engagement_id: int):
    """Delete an engagement entry."""
    success = db.delete_engagement(engagement_id)
    if success:
        return {"message": "Engagement deleted successfully"}
    raise HTTPException(status_code=404, detail="Engagement not found")


# ==================== Metadata Endpoints ====================

@app.post("/api/books/{book_id}/metadata")
async def add_book_metadata(book_id: int, key: str, value: str):
    """Add metadata to a book."""
    book = db.get_book(book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    
    try:
        db.add_metadata(book_id, key, value)
        return {"message": "Metadata added successfully"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/books/{book_id}/metadata")
async def get_book_metadata(book_id: int):
    """Get all metadata for a book."""
    book = db.get_book(book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    
    return db.get_metadata(book_id)


# ==================== Google Books API Proxy ====================

@app.get("/api/search-google")
async def search_google(q: str):
    """Search Google Books by general query."""
    url = f"https://www.googleapis.com/books/v1/volumes?q={q}&key={GOOGLE_BOOKS_API_KEY}"
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(url)
            response.raise_for_status()
            data = response.json()
            
            results = []
            for item in data.get("items", [])[:10]:
                vi = item["volumeInfo"]
                results.append({
                    "title": vi.get("title"),
                    "author": ", ".join(vi.get("authors", [])),
                    "isbn": next((id["identifier"] for id in vi.get("industryIdentifiers", []) if id["type"] in ["ISBN_13", "ISBN_10"]), None),
                    "publication_year": int(vi.get("publishedDate", "")[:4]) if vi.get("publishedDate") else None,
                    "genre": ", ".join(vi.get("categories", [])),
                    "description": vi.get("description"),
                    "cover_image_path": vi.get("imageLinks", {}).get("thumbnail")
                })
            return results
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/lookup-isbn/{isbn}")
async def lookup_isbn(isbn: str):
    """Lookup book information by ISBN using Google Books API."""
    url = f"https://www.googleapis.com/books/v1/volumes?q=isbn:{isbn}&key={GOOGLE_BOOKS_API_KEY}"
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(url)
            response.raise_for_status()
            data = response.json()
            
            if data.get("totalItems", 0) == 0:
                raise HTTPException(status_code=404, detail="No book found with this ISBN")
            
            # Extract relevant info from the first result
            volume_info = data["items"][0]["volumeInfo"]
            
            return {
                "title": volume_info.get("title"),
                "author": ", ".join(volume_info.get("authors", [])),
                "publication_year": int(volume_info.get("publishedDate", "")[:4]) if volume_info.get("publishedDate") else None,
                "genre": ", ".join(volume_info.get("categories", [])),
                "description": volume_info.get("description"),
                "cover_image_path": volume_info.get("imageLinks", {}).get("thumbnail")
            }
        except httpx.HTTPStatusError as e:
            raise HTTPException(status_code=e.response.status_code, detail="Google Books API error")
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))


# ==================== Run Server ====================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=config.HOST, port=config.PORT)
