from datetime import datetime
from enum import Enum
from typing import Dict, Optional
import uuid
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, EmailStr, Field

app = FastAPI()

books_db : Dict[str, dict] = {}
members_db : Dict[str, dict] = {}
borrowings_db : Dict[str, dict] = {}

MAX_BOOKS_PER_MEMBER = 5

class BorrowStatus(str, Enum):
    ACTIVE = "active"
    RETURNED = "returned"

# pydantic books model
class BookCreate(BaseModel):
    title : str = Field(..., min_length=1, max_length=200)
    author : str = Field(..., min_length=1, max_length=100)
    isbn : str = Field(..., min_length=10, max_length=20)
    copies : int = Field(default=1, ge=1)


class BookUpdate(BaseModel):
    title : Optional[str] = Field(None, min_length=1)
    author : Optional[str] = Field(None, min_length=1)
    isbn : Optional[str] = Field(None, min_length=10)

# Member models
class MemberCreate(BaseModel):
    name : str = Field(..., min_length=1, max_length=100)
    email : EmailStr
    phone : Optional[str] = None

# Borrowing Model
class BorrowRequest(BaseModel):
    book_id : str
    member_id : str
    days : int = Field(default=14, ge=1, le=30)

class ReturnRequest(BaseModel):
    book_id : str
    member_id : str

# helper
def generate_id() -> str:
    return str(uuid.uuid4())[:8]

# books endpoints

@app.get("/api/books")
async def get_books(
    available : Optional[bool] = None,
    search : Optional[str] = None
    ):
    books = list(books_db.values())

    # edge case: Filter by availability
    if available is not None:
        books = [b for b in books if b["available"] == available]
    
    # edge case search
    if search:
        search = search.lower()
        books = [b for b in books if search in b['title'].lower() or search in b['author'].lower()]

    return {"data" : books, "total": len(books)}


@app.get("/api/books/{book_id}")
async def get_book(book_id : str):
    if book_id not in books_db:
        raise HTTPException(status_code=404, detail="Book not found")
    return books_db[book_id]

@app.post("/api/books", status_code=201)
async def create_book(book: BookCreate):
    # duplicate isbn
    for b in books_db.values():
        if b['isbn'] == book.isbn:
            raise HTTPException(status_code=409, detail="ISBN already exists")
    
    book_id = generate_id()
    books_db[book_id] = {
        "id" : book_id,
        "title" : book.title.strip(),
        "author": book.author.strip(),
        "isbn" : book.isbn,
        "total_copies" : book.copies,
        "available_copies" : book.copies,
        "available" : True,
        "created_at" : datetime.now()
    }
    return {"message" : "Book created", "data" : books_db[book_id]}


@app.put("/api/books/{book_id}")
async def update_book(book_id : str, book : BookUpdate):
    '''Update book'''
    if book_id not in books_db:
        raise HTTPException(status_code=404, detail="Book not found")

    update_data = book.model_dump(exclude_unset=True)
    print(update_data)

    if not update_data:
        raise HTTPException(status_code=400, detail="No fields to update")
    
    # edge case
    if 'isbn' in update_data:
        for bid, b in books_db.items():
            if bid != book_id and b['isbn'] == update_data['isbn']:
                raise HTTPException(status_code=409, detail="ISBN already exists")

    books_db[book_id].update(update_data)
    return {"message" : "Book updated", "data" : books_db[book_id]}

@app.delete("/api/books/{book_id}")
async def delete_book(book_id : str):
    if book_id not in books_db:
        raise HTTPException(status_code=404, detail="Book not found")

    # edge case, cannot delete if borrowed
    book = books_db[book_id]
    if book['available_copies'] < book['total_copies']:
        raise HTTPException(status_code=409, detail="Book is currently borrowed")

    del books_db[book_id]
    return {"message": "Book deleted"}



