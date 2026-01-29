Question 1: Design a RESTful API for a Library Management System
text

Design endpoints for:

Books (CRUD operations)
Members (registration, borrowing)
Borrowing/returning books
Focus: URL structure, HTTP methods, status codes, request/response bodies




┌─────────────────────────────────────────────────────────────────────────────┐
│                         API ENDPOINT DESIGN                                  │
├─────────────────────────────────────────────────────────────────────────────┤
│ BOOKS:                                                                       │
│   GET    /api/books              - List all books (with pagination)          │
│   GET    /api/books/{id}         - Get single book                           │
│   POST   /api/books              - Create new book                           │
│   PUT    /api/books/{id}         - Update book (full update)                 │
│   PATCH  /api/books/{id}         - Partial update                            │
│   DELETE /api/books/{id}         - Delete book                               │
│                                                                              │
│ MEMBERS:                                                                     │
│   GET    /api/members            - List all members                          │
│   GET    /api/members/{id}       - Get member details                        │
│   POST   /api/members            - Register new member                       │
│   PUT    /api/members/{id}       - Update member                             │
│   DELETE /api/members/{id}       - Delete member                             │
│   GET    /api/members/{id}/books - Get books borrowed by member              │
│                                                                              │
│ BORROWING:                                                                   │
│   POST   /api/borrow             - Borrow a book                             │
│   POST   /api/return             - Return a book                             │
│   GET    /api/borrowings         - List all active borrowings                │
└─────────────────────────────────────────────────────────────────────────────┘