// ==================== Colors ====================
const COLORS = {
    lightgold: "#c5a059",
    darkgold: "#44403c",
    goldHighlight: "#d4a373",
    cream: "#faedcd",
    sage: "#ccd5ae",
    lightSage: "#e9edc9",
    paleYellow: "#fefae0",
    darkBackground: "#1c1917",
    textMuted: "#a8a29e",
    textLight: "#f5f5f4",
    lightgoldTransparent: "rgba(197, 160, 89, 0.1)"
}


// ==================== State Management ====================

const state = {
    books: [],
    locations: {},
    currentView: 'grid',
    selectedRoom: null,
    selectedBookshelf: null,
    selectedShelf: null,
    editingBookId: null,
    tempCoverImage: null,
    // engagementQuery replaces selectedPerson
    engagementQuery: {
        mode: 'INCLUDE', // INCLUDE or EXCLUDE
        person: '',      // '' = Any
        type: 'ANY'      // ANY, READ, BORROWED, etc.
    },
    filters: {
        genres: [],
        yearMin: null,
        yearMax: null,
        minRating: 0,
        availableOnly: false,
        formats: ['Physical', 'Audiobook', 'E-Book']
    },
    charts: {}
};

// ==================== Helpers ====================

const API = {
    BASE: '',
    async request(endpoint, options = {}) {
        try {
            const response = await fetch(`${this.BASE}${endpoint}`, options);
            if (!response.ok) {
                // Try to parse error message from JSON, fallback to status text
                const errorData = await response.json().catch(() => ({}));
                const errorMessage = errorData.detail 
                    ? (typeof errorData.detail === 'object' ? JSON.stringify(errorData.detail) : errorData.detail)
                    : (errorData.message || `API Error: ${response.statusText}`);
                throw new Error(errorMessage);
            }
            return await response.json();
        } catch (error) {
            console.error(`API Request Failed: ${endpoint}`, error.message);
            throw error;
        }
    },
    get: (endpoint) => API.request(endpoint),
    post: (endpoint, body) => API.request(endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body)
    }),
    put: (endpoint, body) => API.request(endpoint, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body)
    }),
    delete: (endpoint) => API.request(endpoint, { method: 'DELETE' }),
    upload: (endpoint, fd) => API.request(endpoint, { method: 'POST', body: fd })
};

const DOM = {
    get: (id) => document.getElementById(id),
    getAll: (selector) => document.querySelectorAll(selector),
    create: (tag, className = '', text = '') => {
        const el = document.createElement(tag);
        if (className) el.className = className;
        if (text) el.textContent = text;
        return el;
    },
    icon: (name, size = 18) => `
        <svg width="${size}" height="${size}" stroke="currentColor" fill="none" stroke-width="2" viewBox="0 0 24 24">
            <use href="#icon-${name}"></use>
        </svg>
    `,
    show: (id) => {
        const el = document.getElementById(id);
        if (el) el.classList.remove('hidden');
    },
    hide: (id) => {
        const el = document.getElementById(id);
        if (el) el.classList.add('hidden');
    },
    toggle: (id, condition) => {
        const el = document.getElementById(id);
        if (el) {
            if (condition) el.classList.remove('hidden');
            else el.classList.add('hidden');
        }
    }
};

// ==================== Data Fetching ====================

const DataService = {
    getBooks: () => API.get('/api/books'),
    searchBooks: (q) => API.get(`/api/search?q=${encodeURIComponent(q)}`),
    getLocations: () => API.get('/api/locations'),
    createBook: (data) => API.post('/api/books', data),
    updateBook: (id, data) => API.put(`/api/books/${id}`, data),
    deleteBook: (id) => API.delete(`/api/books/${id}`),
    
    createLocation: (data) => API.post('/api/locations', data),
    assignLocation: (bookId, locId, qty = 1) => API.post(`/api/books/${bookId}/assign-location`, { location_id: locId, quantity: qty }),
    
    importBooks: (file) => {
        const fd = new FormData();
        fd.append('file', file);
        return API.upload('/api/books/import', fd);
    },
    
    lookupISBN: (isbn) => API.get(`/api/lookup-isbn/${isbn}`),
    searchGoogle: (q) => API.get(`/api/search-google?q=${encodeURIComponent(q)}`),
    
    createEngagement: (bookId, data) => API.post(`/api/books/${bookId}/engagements`, data),
    deleteEngagement: (id) => API.delete(`/api/engagements/${id}`)
};

// ==================== UI Rendering ====================

function renderBookCard(book) {
    const card = DOM.create('div', 'book-card');
    card.onclick = () => showBookDetail(book);
    
    const locationText = book.locations && book.locations.length > 0 
        ? book.locations[0].full_location
        : 'Unassigned';
    
    const formatIconMap = {
        'Audiobook': 'music', // You might want to add a music note icon to sprite
        'E-Book': 'smartphone', // You might want to add smartphone icon
        'Physical': 'book'
    };
    // Fallback if icons aren't perfectly matched, but reusing book for now or adding generic
    // Using simple text/badge for now as icons might not be in sprite yet
    
    card.innerHTML = `
        <div class="book-cover-container">
            ${book.cover_image_path 
                ? `<img class="book-cover-img" src="${book.cover_image_path}" alt="${book.title}" loading="lazy">` 
                : `<div class="book-placeholder">${DOM.icon('book', 32)}</div>`
            }
        </div>
        <div class="book-info">
            <h3>${escapeHtml(book.title)}</h3>
            <div class="author">${book.author ? escapeHtml(book.author) : 'Unknown'}</div>
            <div class="book-badges">
                <span class="badge">${escapeHtml(book.format || 'Physical')}</span>
                ${book.genre ? `<span class="badge">${escapeHtml(book.genre.split(',')[0])}</span>` : ''}
            </div>
        </div>
    `;
    
    return card;
}

function renderBookListItem(book) {
    const item = DOM.create('div', 'book-list-item');
    item.onclick = () => showBookDetail(book);
    
    const locationText = book.locations && book.locations.length > 0
        ? book.locations[0].full_location
        : 'Unassigned';

    item.innerHTML = `
        <div class="book-list-cover">
             ${book.cover_image_path 
                ? `<img src="${book.cover_image_path}" alt="${book.title}">` 
                : `<div style="display:flex;align-items:center;justify-content:center;height:100%;color:var(--text-muted);">${DOM.icon('book', 24)}</div>`
            }
        </div>
        <div class="book-list-details">
            <div class="book-list-meta">
                <div>
                    <h3 style="font-size:1rem; margin-bottom:0.2rem;">${escapeHtml(book.title)}</h3>
                    <div style="color:var(--text-secondary); font-size:0.9rem;">${book.author || 'Unknown'}</div>
                </div>
                <div style="display:flex; gap:0.5rem; flex-wrap:wrap;">
                    <span class="badge">${book.format || 'Physical'}</span>
                    ${book.publication_year ? `<span class="badge">${book.publication_year}</span>` : ''}
                </div>
                <div style="color:var(--text-muted); font-size:0.85rem; display:flex; align-items:center; gap:0.4rem;">
                    ${DOM.icon('map-pin', 14)} ${escapeHtml(locationText)}
                </div>
            </div>
        </div>
    `;
    
    return item;
}

function renderBooks(books) {
    const gridView = DOM.get('booksGrid');
    const listViewItems = DOM.get('booksListItems');
    
    gridView.innerHTML = '';
    listViewItems.innerHTML = '';
    
    // Filtering logic remains largely the same, just clearer
    const searchQuery = DOM.get('searchInput').value.toLowerCase().trim();
    
    let filtered = books.filter(book => {
        // 1. Text Search
        if (searchQuery) {
            const matchesText = [book.title, book.author, book.isbn, book.genre]
                .some(field => field && field.toLowerCase().includes(searchQuery));
            const matchesLoc = book.locations && book.locations.some(l => l.full_location.toLowerCase().includes(searchQuery));
            const matchesEng = book.engagements && book.engagements.some(e => e.person_name.toLowerCase().includes(searchQuery));
            if (!matchesText && !matchesLoc && !matchesEng) return false;
        }

        // 2. Engagement Query (Complex)
        // If "Any Person" is selected (empty string), we generally ignore this filter unless the user explicitly wants to filter by type across everyone.
        // But the common use case for "Any Person" + "Read" might be "Books read by anyone".
        // Let's implement full logic:
        
        const q = state.engagementQuery;
        // Only apply if looking for specific person OR specific type (if person is any)
        if (q.person || q.type !== 'ANY') {
            let limitToPerson = q.person; // might be empty
            let limitToType = q.type;

            // Check if ANY engagement matches criteria
            const matchesCriteria = book.engagements && book.engagements.some(e => {
                const personMatch = !limitToPerson || e.person_name === limitToPerson;
                const typeMatch = limitToType === 'ANY' || e.type === limitToType;
                return personMatch && typeMatch;
            });

            if (q.mode === 'INCLUDE' && !matchesCriteria) return false;
            if (q.mode === 'EXCLUDE' && matchesCriteria) return false;
        }

        // 3. Genres
        if (state.filters.genres.length > 0) {
            if (!book.genre) return false;
            const bookGenres = book.genre.split(',').map(g => g.trim());
            const hasGenre = state.filters.genres.some(g => bookGenres.includes(g));
            if (!hasGenre) return false;
        }

        // 4. Year
        if (state.filters.yearMin && (!book.publication_year || book.publication_year < state.filters.yearMin)) return false;
        if (state.filters.yearMax && (!book.publication_year || book.publication_year > state.filters.yearMax)) return false;

        // 5. Rating
        if (state.filters.minRating > 0) {
            const avg = calculateAverageRating(book);
            if (avg < state.filters.minRating) return false;
        }

        // 6. Availability
        if (state.filters.availableOnly) {
            const isBorrowed = book.engagements && book.engagements.some(e => e.type === 'BORROWED');
            if (isBorrowed) return false;
        }

        // 7. Format
        if (!state.filters.formats.includes(book.format || 'Physical')) return false;

        return true;
    });

    initEngagementFilters();
    updateGenreFilters();

    if (filtered.length === 0) {
        const msg = '<p class="state-container">No books match your criteria.</p>';
        gridView.innerHTML = msg;
        listViewItems.innerHTML = msg;
        return;
    }
    
    filtered.forEach(book => {
        gridView.appendChild(renderBookCard(book));
        listViewItems.appendChild(renderBookListItem(book));
    });
}

function calculateAverageRating(book) {
    if (!book.engagements || book.engagements.length === 0) return 0;
    const ratings = book.engagements.filter(e => e.rating).map(e => e.rating);
    if (ratings.length === 0) return 0;
    return ratings.reduce((a, b) => a + b, 0) / ratings.length;
}

// ==================== Filters Rendering ====================

function updateGenreFilters() {
    const container = DOM.get('genreFilters');
    if (container.children.length > 0) return; // Don't re-render if populated

    const genres = new Set();
    state.books.forEach(b => {
        if (b.genre) b.genre.split(',').forEach(g => genres.add(g.trim()));
    });

    [...genres].sort().forEach(genre => {
        const label = DOM.create('label', 'checkbox-label');
        const input = DOM.create('input');
        input.type = 'checkbox';
        input.value = genre;
        input.checked = state.filters.genres.includes(genre);
        input.onchange = (e) => {
            if (e.target.checked) state.filters.genres.push(genre);
            else state.filters.genres = state.filters.genres.filter(g => g !== genre);
            renderBooks(state.books);
        };
        label.appendChild(input);
        label.appendChild(document.createTextNode(genre));
        container.appendChild(label);
    });
}

function initEngagementFilters() {
    // Populate Person dropdown if not already populated or needs refresh
    const select = DOM.get('queryPerson');
    // Save current selection
    const currentVal = select.value;
    
    // Clear except first option
    while (select.options.length > 1) {
        select.remove(1);
    }
    
    const people = new Set();
    state.books.forEach(b => {
        if (b.engagements) b.engagements.forEach(e => people.add(e.person_name));
    });
    
    [...people].sort().forEach(person => {
        const opt = document.createElement('option');
        opt.value = person;
        opt.textContent = person;
        select.appendChild(opt);
    });
    
    // Restore selection if still valid, otherwise reset
    if ([...select.options].some(o => o.value === currentVal)) {
        select.value = currentVal;
    } else {
        select.value = "";
    }
}

function handleEngagementQueryChange() {
    state.engagementQuery.mode = DOM.get('queryMode').value;
    state.engagementQuery.person = DOM.get('queryPerson').value;
    state.engagementQuery.type = DOM.get('queryType').value;
    renderBooks(state.books);
}

// ==================== Location View Rendering ====================

function renderLocationView() {
    const rooms = Object.keys(state.locations.rooms || {}).sort();
    renderFilterList('roomList', ['No Location', ...rooms], state.selectedRoom, selectRoom);
    
    const bsSection = DOM.get('bookshelfSection');
    const sSection = DOM.get('shelfSection');
    
    // Bookshelves
    if (state.selectedRoom && state.selectedRoom !== 'No Location') {
        DOM.show('bookshelfSection');
        const bookshelves = [...new Set(state.locations.locations
            .filter(l => l.room === state.selectedRoom && l.bookshelf_number)
            .map(l => l.bookshelf_number)
        )].sort((a,b) => a - b).map(n => `Bookshelf ${n}`);
        
        renderFilterList('bookshelfList', bookshelves, state.selectedBookshelf ? `Bookshelf ${state.selectedBookshelf}` : null, (val) => {
            selectBookshelf(parseInt(val.split(' ')[1]));
        });
    } else {
        DOM.hide('bookshelfSection');
        DOM.hide('shelfSection');
    }
    
    // Shelves
    if (state.selectedBookshelf) {
        DOM.show('shelfSection');
        const shelves = [...new Set(state.locations.locations
            .filter(l => l.room === state.selectedRoom && l.bookshelf_number === state.selectedBookshelf && l.shelf_number)
            .map(l => l.shelf_number)
        )].sort((a,b) => a - b).map(n => `Shelf ${n}`);
        
        renderFilterList('shelfList', shelves, state.selectedShelf ? `Shelf ${state.selectedShelf}` : null, (val) => {
            selectShelf(parseInt(val.split(' ')[1]));
        });
    } else {
        DOM.hide('shelfSection');
    }
    
    updateLocationBooks();
}

function renderFilterList(id, items, selected, onSelect) {
    const list = DOM.get(id);
    list.innerHTML = '';
    if (items.length === 0) {
        list.innerHTML = '<div style="padding:0.5rem; color:var(--text-muted); font-style:italic; font-size:0.85rem;">None</div>';
        return;
    }
    items.forEach(item => {
        const div = DOM.create('div', `filter-item ${item === selected ? 'active' : ''}`, item);
        div.onclick = () => onSelect(item);
        list.appendChild(div);
    });
}

function selectRoom(room) {
    state.selectedRoom = (state.selectedRoom === room) ? null : room;
    state.selectedBookshelf = null;
    state.selectedShelf = null;
    renderLocationView();
}

function selectBookshelf(n) {
    state.selectedBookshelf = (state.selectedBookshelf === n) ? null : n;
    state.selectedShelf = null;
    renderLocationView();
}

function selectShelf(n) {
    state.selectedShelf = (state.selectedShelf === n) ? null : n;
    renderLocationView();
}

function updateLocationBooks() {
    const grid = DOM.get('locationBooks');
    if (!state.selectedRoom) {
        grid.innerHTML = '<p class="state-container">Select a room to browse.</p>';
        return;
    }
    
    // Filter logic
    const matches = state.books.filter(b => {
        if (state.selectedRoom === 'No Location') return !b.locations || b.locations.length === 0;
        if (!b.locations) return false;
        return b.locations.some(l => {
            const loc = l.location;
            if (loc.room !== state.selectedRoom) return false;
            if (state.selectedBookshelf && loc.bookshelf_number !== state.selectedBookshelf) return false;
            if (state.selectedShelf && loc.shelf_number !== state.selectedShelf) return false;
            return true;
        });
    });
    
    grid.innerHTML = '';
    if (matches.length === 0) {
        grid.innerHTML = '<p class="state-container">No books found here.</p>';
        return;
    }
    
    matches.sort((a,b) => a.title.localeCompare(b.title)).forEach(b => grid.appendChild(renderBookCard(b)));
}

// ==================== Details Modal ====================

function showBookDetail(book) {
    const content = DOM.get('bookDetailContent');
    
    const locationsHtml = book.locations && book.locations.length > 0
        ? book.locations.map(l => `
            <div style="margin-top:0.5rem; display:flex; gap:0.5rem; align-items:center;">
                ${DOM.icon('map-pin', 16)} <span>${escapeHtml(l.full_location)}</span>
            </div>
        `).join('')
        : '<div style="color:var(--text-muted);">Not shelved</div>';
        
    const engagementsHtml = book.engagements && book.engagements.length > 0
        ? book.engagements.map(e => `
            <div class="engagement-card" style="padding:0.8rem; background:var(--bg-tertiary); margin-bottom:0.8rem; border-radius:var(--radius-sm);">
                <div style="display:flex; justify-content:space-between; margin-bottom:0.3rem;">
                    <strong>${escapeHtml(e.person_name)}</strong>
                    <span style="font-size:0.8rem; color:var(--text-muted);">${new Date(e.date).toLocaleDateString()}</span>
                </div>
                <div style="display:flex; gap:0.5rem; font-size:0.85rem; align-items:center;">
                    <span class="badge" style="background:var(--bg-secondary);">${e.type}</span>
                    ${e.rating ? `<span style="color:var(--accent-primary);">★ ${e.rating}</span>` : ''}
                </div>
                ${e.comment ? `<p style="margin-top:0.5rem; font-style:italic; font-size:0.9rem;">"${escapeHtml(e.comment)}"</p>` : ''}
                <div style="text-align:right; margin-top:0.5rem;">
                     <button class="btn btn-danger btn-sm" onclick="confirmDeleteEngagement(event, ${book.id}, ${e.id})">Delete</button>
                </div>
            </div>
        `).join('')
        : '<p style="color:var(--text-muted);">No history recorded.</p>';

    content.innerHTML = `
        <div style="display: flex; gap: 2rem; flex-wrap: wrap;">
            <div style="flex: 0 0 160px;">
                ${book.cover_image_path 
                    ? `<img src="${book.cover_image_path}" style="width:100%; border-radius:2px; box-shadow:var(--shadow-md);">` 
                    : `<div style="width:100%; aspect-ratio:2/3; background:var(--bg-tertiary); display:flex; align-items:center; justify-content:center; color:var(--text-muted);">${DOM.icon('book', 48)}</div>`
                }
            </div>
            <div style="flex: 1; min-width: 250px;">
                <h2 style="font-size:1.5rem; margin-bottom:0.25rem;">${escapeHtml(book.title)}</h2>
                <div style="color:var(--text-secondary); font-size:1.1rem; margin-bottom:1rem;">by ${escapeHtml(book.author || 'Unknown')}</div>
                
                <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(140px, 1fr)); gap:1rem; font-size:0.9rem; margin-bottom:1.5rem;">
                    <div><strong>ISBN:</strong> ${book.isbn || '-'}</div>
                    <div><strong>Year:</strong> ${book.publication_year || '-'}</div>
                    <div><strong>Format:</strong> ${book.format || 'Physical'}</div>
                    <div><strong>Genre:</strong> ${book.genre || '-'}</div>
                </div>
                
                <div style="margin-bottom:1.5rem;">
                    ${escapeHtml(book.description || 'No description.')}
                </div>
            </div>
        </div>
        
        <div style="margin-top:2rem; padding-top:1.5rem; border-top:1px solid var(--border-subtle); display:grid; grid-template-columns:repeat(auto-fit, minmax(300px, 1fr)); gap:2rem;">
            <div>
                <h3 style="font-size:1.1rem; border-bottom:1px solid var(--border-subtle); padding-bottom:0.5rem; margin-bottom:1rem;">Location</h3>
                ${locationsHtml}
            </div>
            <div>
                <div style="display:flex; justify-content:space-between; align-items:center; border-bottom:1px solid var(--border-subtle); padding-bottom:0.5rem; margin-bottom:1rem;">
                    <h3 style="font-size:1.1rem; margin:0;">Engagement</h3>
                    <button class="btn btn-secondary btn-sm" onclick="showAddEngagement(${book.id})">+ Add</button>
                </div>
                <div style="max-height:300px; overflow-y:auto; padding-right:0.5rem;">
                    ${engagementsHtml}
                </div>
            </div>
        </div>
        
        <div style="margin-top:2rem; padding-top:1.5rem; border-top:1px solid var(--border-subtle); display:flex; justify-content:flex-end; gap:1rem;">
             <button class="btn btn-secondary" onclick="editBook(${book.id})">Edit Book</button>
             <button class="btn btn-danger" onclick="confirmDeleteBook(${book.id})">Delete Book</button>
        </div>
    `;
    
    DOM.get('bookModal').classList.add('active');
}

// ==================== Actions ====================

async function loadBooks() {
    DOM.show('loadingState');
    DOM.hide('errorState');
    
    try {
        const [books, locations] = await Promise.all([
            DataService.getBooks(),
            DataService.getLocations()
        ]);
        state.books = books;
        state.locations = locations;
        renderBooks(books);
        DOM.hide('loadingState');
    } catch (err) {
        DOM.hide('loadingState');
        DOM.show('errorState');
        DOM.get('errorState').querySelector('.error-message').innerText = err.message;
    }
}

async function handleBookFormSubmit(e) {
    if(e) e.preventDefault();
    const form = DOM.get('bookForm');
    const formData = new FormData(form);
    
    const bookData = {
        title: formData.get('title'),
        author: formData.get('author') || null,
        isbn: formData.get('isbn') || null,
        publication_year: formData.get('publication_year') ? parseInt(formData.get('publication_year')) : null,
        genre: formData.get('genre') || null,
        description: formData.get('description') || null,
        cover_image_path: state.tempCoverImage || null,
        format: formData.get('format')
    };
    
    try {
        let bookId = state.editingBookId;
        if (bookId) {
            await DataService.updateBook(bookId, bookData);
        } else {
            const res = await DataService.createBook(bookData);
            bookId = res.id;
        }
        
        // Location logic
        const room = DOM.get('locationRoom').value;
        if (room) {
            const locData = {
                room, 
                bookshelf_number: DOM.get('bookshelfNumber').value ? parseInt(DOM.get('bookshelfNumber').value) : null,
                shelf_number: DOM.get('shelfNumber').value ? parseInt(DOM.get('shelfNumber').value) : null,
                position: DOM.get('locationPosition').value ? parseInt(DOM.get('locationPosition').value) : null
            };
            await DataService.createLocation(locData).then(loc => DataService.assignLocation(bookId, loc.id));
        }
        
        DOM.get('addBookModal').classList.remove('active');
        loadBooks();
        return true;
    } catch (err) {
        alert(err.message);
        return false;
    }
}

async function handleSaveAndAdd(e) {
    e.preventDefault();
    if (await handleBookFormSubmit()) {
        showAddBookForm(); 
    }
}

function showAddBookForm() {
    state.editingBookId = null;
    state.tempCoverImage = null;
    DOM.get('formTitle').innerText = 'Add New Book';
    DOM.get('bookForm').reset();
    DOM.get('googleSearchResults').innerHTML = '';
    DOM.hide('googleSearchResults');
    updateLocationDatalists();
    DOM.get('addBookModal').classList.add('active');
}

async function editBook(id) {
    const book = state.books.find(b => b.id === id);
    if(!book) return;
    
    state.editingBookId = id;
    state.tempCoverImage = book.cover_image_path;
    DOM.get('bookModal').classList.remove('active');
    
    DOM.get('formTitle').innerText = 'Edit Book';
    DOM.get('bookTitle').value = book.title;
    DOM.get('bookAuthor').value = book.author || '';
    DOM.get('bookISBN').value = book.isbn || '';
    DOM.get('bookYear').value = book.publication_year || '';
    DOM.get('bookGenre').value = book.genre || '';
    DOM.get('bookDescription').value = book.description || '';
    DOM.get('bookFormat').value = book.format || 'Physical';
    
    if (book.locations && book.locations.length) {
        const l = book.locations[0].location;
        DOM.get('locationRoom').value = l.room || '';
        DOM.get('bookshelfNumber').value = l.bookshelf_number || '';
        DOM.get('shelfNumber').value = l.shelf_number || '';
        DOM.get('locationPosition').value = l.position || '';
    }
    
    DOM.get('addBookModal').classList.add('active');
}

async function confirmDeleteBook(id) {
    if(confirm('Delete this book permanently?')) {
        await DataService.deleteBook(id);
        DOM.get('bookModal').classList.remove('active');
        loadBooks();
    }
}

// ==================== Engagement ====================

function showAddEngagement(bookId) {
    DOM.get('engagementBookId').value = bookId;
    DOM.get('engagementForm').reset();
    DOM.get('engagementDate').valueAsDate = new Date();
    DOM.get('engagementModal').classList.add('active');
}

async function handleEngagementSubmit(e) {
    e.preventDefault();
    const bookId = DOM.get('engagementBookId').value;
    const data = {
        person_name: DOM.get('engagementPerson').value,
        type: DOM.get('engagementType').value,
        rating: DOM.get('engagementRating').value ? parseInt(DOM.get('engagementRating').value) : null,
        comment: DOM.get('engagementComment').value,
        date: DOM.get('engagementDate').value
    };
    
    try {
        await DataService.createEngagement(bookId, data);
        DOM.get('engagementModal').classList.remove('active');
        const refreshedBook = await API.get(`/api/books/${bookId}`);
        showBookDetail(refreshedBook);
        loadBooks(); 
    } catch(err) {
        alert(err.message);
    }
}

async function confirmDeleteEngagement(e, bookId, engId) {
    e.stopPropagation();
    if(confirm('Delete this entry?')) {
        await DataService.deleteEngagement(engId);
        const refreshedBook = await API.get(`/api/books/${bookId}`);
        showBookDetail(refreshedBook);
        loadBooks();
    }
}

// ==================== Google Search ====================

async function handleGoogleSearch() {
    const q = DOM.get('googleSearchQuery').value.trim();
    if(q.length < 2) return;
    
    const container = DOM.get('googleSearchResults');
    DOM.show('googleSearchResults');
    container.innerHTML = '<div style="padding:0.5rem;">Searching...</div>';
    
    try {
        const results = await DataService.searchGoogle(q);
        if(results.length === 0) {
            container.innerHTML = '<div style="padding:0.5rem;">No results.</div>';
            return;
        }
        
        container.innerHTML = results.map((b, i) => `
            <div class="suggestion-item" onclick="applyGoogleBook(${i})" style="padding:0.5rem; border-bottom:1px solid var(--border-subtle); cursor:pointer; display:flex; gap:0.5rem;">
                <img src="${b.cover_image_path || ''}" style="width:30px; height:45px; object-fit:cover; background:var(--bg-tertiary);">
                <div>
                    <div style="font-weight:bold;">${escapeHtml(b.title)}</div>
                    <div style="font-size:0.8rem; color:var(--text-secondary);">${escapeHtml(b.author)}</div>
                </div>
            </div>
        `).join('');
        
        state.googleResults = results;
    } catch(err) {
        console.error(err);
        container.innerHTML = '<div style="padding:0.5rem; color:var(--accent-error);">Error searching.</div>';
    }
}

window.applyGoogleBook = (index) => {
    const book = state.googleResults[index];
    if(!book) return;
    DOM.get('bookTitle').value = book.title || '';
    DOM.get('bookAuthor').value = book.author || '';
    DOM.get('bookISBN').value = book.isbn || '';
    DOM.get('bookYear').value = book.publication_year || '';
    DOM.get('bookGenre').value = book.genre || '';
    DOM.get('bookDescription').value = book.description || '';
    state.tempCoverImage = book.cover_image_path;
    DOM.hide('googleSearchResults');
};

// ==================== Init & Listeners ====================

function init() {
    loadBooks();
    
    // View Switchers
    ['grid', 'list', 'location', 'insights'].forEach(view => {
        DOM.get(`${view}ViewBtn`).onclick = () => {
            state.currentView = view;
            document.querySelectorAll('.view-btn').forEach(b => b.classList.remove('active'));
            DOM.get(`${view}ViewBtn`).classList.add('active');
            
            DOM.toggle('collectionView', view === 'grid' || view === 'list');
            DOM.toggle('booksGrid', view === 'grid');
            DOM.toggle('booksListItems', view === 'list');
            DOM.toggle('locationView', view === 'location');
            DOM.toggle('insightsView', view === 'insights');
            
            if (view === 'grid' || view === 'list') renderBooks(state.books);
            if (view === 'location') renderLocationView();
            if (view === 'insights') renderInsights();
        };
    });
    
    // Search
    let timeout;
    DOM.get('searchInput').oninput = (e) => {
        clearTimeout(timeout);
        timeout = setTimeout(() => renderBooks(state.books), 300); 
    };
    
    // Modal Closers
    DOM.getAll('.modal-close, .cancel-btn').forEach(el => {
        el.onclick = () => el.closest('.modal').classList.remove('active');
    });
    
    // Forms
    DOM.get('addNewBookBtn').onclick = showAddBookForm;
    DOM.get('importCSVBtn').onclick = () => DOM.get('csvFileInput').click();
    DOM.get('csvFileInput').onchange = async (e) => {
        if(e.target.files[0]) {
            try {
                await DataService.importBooks(e.target.files[0]);
                loadBooks();
            } catch(err) { alert(err.message); }
            e.target.value = '';
        }
    };
    
    DOM.get('bookForm').onsubmit = handleBookFormSubmit;
    DOM.get('saveAndAddBtn').onclick = handleSaveAndAdd;
    
    DOM.get('searchGoogleBtn').onclick = handleGoogleSearch;
    DOM.get('googleSearchQuery').onkeypress = (e) => { if(e.key === 'Enter') { e.preventDefault(); handleGoogleSearch(); }};
    
    DOM.get('engagementForm').onsubmit = handleEngagementSubmit;
    
    DOM.get('retryBtn').onclick = loadBooks;
    
    DOM.get('clearFiltersBtn').onclick = () => {
        state.filters = { genres: [], yearMin: null, yearMax: null, minRating: 0, availableOnly: false, formats: ['Physical', 'Audiobook', 'E-Book'] };
        state.engagementQuery = { mode: 'INCLUDE', person: '', type: 'ANY' };
        DOM.get('queryMode').value = 'INCLUDE';
        DOM.get('queryPerson').value = '';
        DOM.get('queryType').value = 'ANY';
        DOM.get('searchInput').value = '';
        DOM.getAll('#formatFilters input').forEach(i => i.checked = true);
        renderBooks(state.books);
    };
    
    // Setup Filters inputs
    DOM.get('yearMin').oninput = (e) => { state.filters.yearMin = e.target.value; renderBooks(state.books); };
    DOM.get('yearMax').oninput = (e) => { state.filters.yearMax = e.target.value; renderBooks(state.books); };
    DOM.get('minRatingFilter').onchange = (e) => { state.filters.minRating = parseInt(e.target.value); renderBooks(state.books); };
    DOM.get('availableOnlyFilter').onchange = (e) => { state.filters.availableOnly = e.target.checked; renderBooks(state.books); };

    // Engagement Query Listeners
    DOM.get('queryMode').onchange = handleEngagementQueryChange;
    DOM.get('queryPerson').onchange = handleEngagementQueryChange;
    DOM.get('queryType').onchange = handleEngagementQueryChange;
}

// Datalist helper
function updateLocationDatalists() {
    const list = DOM.get('roomDatalist');
    list.innerHTML = Object.keys(state.locations.rooms || {}).map(r => `<option value="${r}">`).join('');
}

// Utility
function escapeHtml(text) {
    if (!text) return '';
    return text.toString().replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#039;");
}

function renderInsights() {
    if (typeof Chart === 'undefined') {
        console.warn('Chart.js not loaded');
        return;
    }

    // Colors
    const colors = {
        primary: [
            COLORS.goldHighlight, 
            COLORS.cream, 
            COLORS.sage, 
            COLORS.lightSage, 
            COLORS.paleYellow
        ],
        wood: ['#a98467', '#6c584c', '#adc178', '#dde5b6'],
        monochrome: ['#e5e5e5', '#ca6702', '#bb3e03', '#ae2012']
    };

    // Helper to destroy old chart
    const destroy = (key) => { if(state.charts[key]) state.charts[key].destroy(); };

    // 1. Genre Distribution (Doughnut)
    destroy('genre');
    const genreCtx = DOM.get('genreChart');
    if (genreCtx) {
        const genres = {};
        state.books.forEach(b => (b.genre||'Unknown').split(',').forEach(g => {
            const k = g.trim() || 'Unknown';
            genres[k] = (genres[k]||0)+1;
        }));
        
        state.charts.genre = new Chart(genreCtx, {
            type: 'doughnut',
            data: {
                labels: Object.keys(genres),
                datasets: [{ 
                    data: Object.values(genres), 
                    backgroundColor: colors.primary,
                    borderColor: COLORS.darkBackground,
                    borderWidth: 2
                }]
            },
            options: { 
                responsive: true,
                plugins: { 
                    legend: { position: 'right', labels: { color: COLORS.textMuted, font: { family: 'Libre Baskerville' } } } 
                } 
            }
        });
    }

    // 2. Books by Room (Bar)
    destroy('location');
    const locCtx = DOM.get('locationChart');
    if (locCtx) {
        const rooms = {};
        state.books.forEach(b => {
             if(b.locations && b.locations.length) {
                 b.locations.forEach(l => {
                     const r = l.location.room;
                     rooms[r] = (rooms[r]||0) + 1;
                 });
             } else {
                 rooms['Unassigned'] = (rooms['Unassigned']||0) + 1;
             }
        });

        state.charts.location = new Chart(locCtx, {
            type: 'bar',
            data: {
                labels: Object.keys(rooms),
                datasets: [{
                    label: 'Books',
                    data: Object.values(rooms),
                    backgroundColor: COLORS.lightgold,
                    borderRadius: 2
                }]
            },
            options: {
                responsive: true,
                indexAxis: 'y',
                scales: {
                    x: { grid: { color: COLORS.darkgold }, ticks: { color: COLORS.textMuted } },
                    y: { grid: { display: false }, ticks: { color: COLORS.textLight, font: { family: 'Libre Baskerville' } } }
                },
                plugins: { legend: { display: false } }
            }
        });
    }

    // 3. Publication Timeline (Line)
    destroy('timeline');
    const timeCtx = DOM.get('timelineChart');
    if (timeCtx) {
        const years = {};
        state.books.forEach(b => {
            if(b.publication_year && b.publication_year > 1800) {
                // Group by decade
                const decade = Math.floor(b.publication_year / 10) * 10;
                years[decade] = (years[decade]||0) + 1;
            }
        });
        
        const sortedDecades = Object.keys(years).sort();
        
        state.charts.timeline = new Chart(timeCtx, {
            type: 'line',
            data: {
                labels: sortedDecades,
                datasets: [{
                    label: 'Books per Decade',
                    data: sortedDecades.map(d => years[d]),
                    borderColor: COLORS.lightgold,
                    backgroundColor: COLORS.lightgoldTransparent,
                    fill: true,
                    tension: 0.4
                }]
            },
            options: {
                responsive: true,
                scales: {
                    x: { grid: { color: COLORS.darkgold }, ticks: { color: COLORS.textMuted } },
                    y: { grid: { color: COLORS.darkgold }, ticks: { color: COLORS.textMuted } }
                },
                plugins: { legend: { display: false } }
            }
        });
    }

    // 4. Reading Progress (Books Read by Person)
    destroy('reading');
    const readCtx = DOM.get('readingChart');
    if (readCtx) {
        const readers = {};
        state.books.forEach(b => {
             if(b.engagements) {
                 // Use a Set to avoid double counting if a person has multiple engagements on one book (though unlikely for READ)
                 const bookReaders = new Set();
                 b.engagements.forEach(e => {
                     if(e.type === 'READ') bookReaders.add(e.person_name);
                 });
                 bookReaders.forEach(reader => {
                     readers[reader] = (readers[reader]||0) + 1;
                 });
             }
        });
        
        // Sort by count
        const sortedReaders = Object.entries(readers).sort((a,b) => b[1] - a[1]);

        state.charts.reading = new Chart(readCtx, {
            type: 'bar',
            data: {
                labels: sortedReaders.map(r => r[0]),
                datasets: [{
                    label: 'Books Read',
                    data: sortedReaders.map(r => r[1]),
                    backgroundColor: COLORS.lightgold,
                    borderRadius: 2
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                indexAxis: 'y',
                scales: {
                    x: { grid: { color: COLORS.darkgold }, ticks: { color: COLORS.textMuted } },
                    y: { grid: { display: false }, ticks: { color: COLORS.textLight, font: { family: 'Libre Baskerville' } } }
                },
                plugins: { legend: { display: false } }
            }
        });
    }
}

window.handleFormatFilterChange = (cb) => {
    if(cb.checked) state.filters.formats.push(cb.value);
    else state.filters.formats = state.filters.formats.filter(f => f !== cb.value);
    renderBooks(state.books);
};

document.addEventListener('DOMContentLoaded', init);
