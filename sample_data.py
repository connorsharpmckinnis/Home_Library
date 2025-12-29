"""Sample data script to populate the Home Library database."""

from database import DatabaseManager, Book, Location

def populate_sample_data():
    """Populate the database with sample books and locations."""
    
    db = DatabaseManager("library.db")
    db.initialize_database()
    
    print("Creating sample locations...")
    
    # Create locations
    locations = [
        Location(room="Living Room", bookshelf_number=1, shelf_number=1, position=1),
        Location(room="Living Room", bookshelf_number=1, shelf_number=1, position=2),
        Location(room="Living Room", bookshelf_number=1, shelf_number=2, position=1),
        Location(room="Bedroom", bookshelf_number=1, shelf_number=1, position=1),
        Location(room="Office", bookshelf_number=1, shelf_number=1, position=1),
        Location(room="Office", bookshelf_number=1, shelf_number=2, position=1),
    ]
    
    location_ids = []
    for loc in locations:
        location_id = db.add_location(loc)
        location_ids.append(location_id)
        print(f"  Created: {loc.get_full_location()}")
    
    print("\nCreating sample books...")
    
    # Create sample books
    books = [
        Book(
            title="The Pragmatic Programmer",
            author="David Thomas, Andrew Hunt",
            isbn="978-0135957059",
            publication_year=2019,
            genre="Programming",
            description="A comprehensive guide to software craftsmanship and best practices.",
            read_by=["Connor"]
        ),
        Book(
            title="Clean Code",
            author="Robert C. Martin",
            isbn="978-0132350884",
            publication_year=2008,
            genre="Programming",
            description="A handbook of agile software craftsmanship.",
            read_by=["Connor"]
        ),
        Book(
            title="Dune",
            author="Frank Herbert",
            isbn="978-0441172719",
            publication_year=1965,
            genre="Science Fiction",
            description="A science fiction masterpiece set on the desert planet Arrakis.",
            read_by=["Connor", "Elizabeth"]
        ),
        Book(
            title="The Hobbit",
            author="J.R.R. Tolkien",
            isbn="978-0547928227",
            publication_year=1937,
            genre="Fantasy",
            description="The prelude to The Lord of the Rings.",
            read_by=["Elizabeth"]
        ),
        Book(
            title="Sapiens",
            author="Yuval Noah Harari",
            isbn="978-0062316110",
            publication_year=2015,
            genre="History",
            description="A brief history of humankind.",
            read_by=["Connor", "Elizabeth"]
        ),
        Book(
            title="Atomic Habits",
            author="James Clear",
            isbn="978-0735211292",
            publication_year=2018,
            genre="Self-Help",
            description="An easy and proven way to build good habits and break bad ones.",
            read_by=["Connor"]
        ),
        Book(
            title="1984",
            author="George Orwell",
            isbn="978-0451524935",
            publication_year=1949,
            genre="Fiction",
            description="A dystopian social science fiction novel.",
            read_by=["Connor", "Elizabeth"]
        ),
        Book(
            title="The Design of Everyday Things",
            author="Don Norman",
            isbn="978-0465050659",
            publication_year=2013,
            genre="Design",
            description="A powerful primer on how design serves as communication between object and user.",
            read_by=["Connor"]
        ),
    ]
    
    # Add books and assign to locations
    for i, book in enumerate(books):
        book_id = db.add_book(book)
        # Assign to a location (cycle through available locations)
        location_id = location_ids[i % len(location_ids)]
        db.assign_book_to_location(book_id, location_id)
        print(f"  Added: {book.title} by {book.author}")
    
    print(f"\n✅ Successfully created {len(books)} books and {len(locations)} locations!")
    print("Database is ready to use.")

if __name__ == "__main__":
    populate_sample_data()
