# Home Library System

A comprehensive, aesthetically refined home library management system. Track physical locations of books, manage reading statuses across your household, and visualize your collection with powerful insights.

## ✨ Features

### 📚 Core Management

- **Book Management**: Add, edit, delete, and search books.
- **Google Books Integration**: Automatically fetch book details and cover images by ISBN or title search.
- **CSV Import**: Bulk import your library from spreadsheets.
- **Flexible Metadata**: Store custom key-value data for any book.

### 📍 Location Tracking (Granular)

- **Hierarchy**: Room → Bookshelf → Shelf → Position.
- **Visual Navigation**: Browse your library virtually by filtering down to specific rooms and shelves.
- **Location Insights**: See exactly where every copy of a book is located.

### 👥 Engagement & Social

- **Person-Centric Tracking**: Track not just _if_ a book is read, but _who_ read it.
- **Engagement Types**:
  - **READ**: Completed books.
  - **TO_READ**: Personal reading lists.
  - **BORROWED**: Track books lent out to friends.
  - **GIFTED**: Track books given as gifts.
  - **WISH_LIST**: Books you want to acquire.
- **Advanced Filtering**: "Sentence-style" query builder (e.g., "Show books that [Connor] has [Read]").

### 📊 Visualization & Insights

- **Interactive Charts**:
  - **Genre Distribution**: Doughnut chart of your collection's genres.
  - **Books by Room**: Bar chart showing volume per room.
  - **Publication Timeline**: Line graph of your collection's age.
  - **Reading Progress**: Horizontal bar chart comparing books read per person.
- **Aesthetic**: Custom "Dark Wood & Gold" theme with responsive, glassmorphic UI elements.

## 🛠 Tech Stack

- **Frontend**: Vanilla JavaScript (ES6+), CSS3 (Variables, Grid/Flexbox), Chart.js (Visualization).
- **Backend**: Python 3.9+, FastAPI.
- **Database**: SQLite3 (File-based, zero configuration).
- **Styling**: Custom CSS variables for easy theming (Gold/Dark Wood palette).

## 🚀 Installation

1. **Clone the repository**:

   ```bash
   git clone <repository-url>
   cd Home_Library
   ```

2. **Install dependencies**:

   ```bash
   pip install -r requirements.txt
   ```

3. **Run the server**:

   ```bash
   uvicorn server:app --reload
   ```

4. **Access the app**:
   Open your browser to `http://localhost:8000`.

## 📖 Usage Guide

### adding Books

1. Click **+ Add Book**.
2. **Quick Search**: Type a title or ISBN in the top "Quick Search" bar and hit Enter. Select a result to auto-fill the form.
3. **Manual Entry**: Fill in details manually if preferred.
4. **Location**: Select or type a Room, Bookshelf, and Shelf numbers to assign a physical spot.

### Managing Engagements (Reading Status)

1. Click on any book card to open details.
2. In the **Engagement** section, click **+ Add**.
3. Select the **Person** (e.g., "Connor").
4. Select the **Type** (e.g., "Read", "To Read").
5. Optionally add a **Rating** (1-5) and **Comments**.

### Filtering

- **Sidebar Filters**: Filter by Genre, Year, Rating, or Format (Audiobook/Physical/E-Book).
- **Engagement Query**: Use the "Engagement Query" builder at the top of the sidebar.
  - _Example_: "Show books that **Elizabeth** has **Borrowed**".

## 📂 Project Structure

```
Home_Library/
├── database/
│   ├── schema.sql           # SQL definitions
│   ├── models.py            # Pydantic & Data classes
│   └── db_manager.py        # SQLite interaction logic
├── static/
│   ├── index.html           # Single Page Application entry
│   ├── styles.css           # Global theme & components
│   └── app.js               # Frontend controller & state
├── server.py                # FastAPI routes & business logic
└── requirements.txt         # Dependencies
```

## 🎨 Theme Customization

Colors are centralized in `static/app.js` under the `COLORS` object and in `static/styles.css` under `:root`.

- **Primary**: Deepest Stone/Wood (`#12100e`)
- **Accent**: Antique Gold (`#d4a373`)
- **Success**: Moss Green (`#3f6212`)
- **Error**: Wax Seal Red (`#9f1239`)

## 📝 License

This project is for personal use and modification. Enjoy building your library!
