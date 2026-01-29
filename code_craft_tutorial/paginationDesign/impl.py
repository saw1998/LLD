
from datetime import datetime
from typing import Dict, List, Optional
from fastapi import FastAPI, Query
from pydantic import BaseModel, Field


app = FastAPI()

# Fake database

POST_DB : list[dict] = [
    {"id": i, "content" : f"Post {i}", "created_at": datetime(2025, 1,1,i%24), "author_id":i%100 }
    for i in range(1, 10001) #10 k posts
]

# Pydantic Models

class Post(BaseModel):
    id: int
    content : str
    created_at : datetime
    author_id : int

class OffsetPage(BaseModel):
    data : List[Post]
    total : int = Field(ge=0)
    page : int = Field(ge=1)
    per_page : int = Field(ge=1)
    total_pages : int = Field(ge=0)

class CursorPage(BaseModel):
    data : list[Post]
    next_cursor : Optional[str]
    prev_cursor : Optional[str]
    has_more : bool

# apis

# offset pagination simple
@app.get("/feed/offset", response_model=OffsetPage)
def get_feed_offset(
    page : int = Query(1, ge=1, le=1000),
    per_page : int = Query(20, ge=1, le=100)
):
    """
    Problems:
    - offset 1000000 scans 1M rows (slow!)
    - New posts shift everything (duplicates/missed items)
    """

    # sort by newest first
    sorted_posts = sorted(POST_DB, key=lambda x: x["created_at"], reverse=True)

    total = len(sorted_posts)
    start = (page-1)*per_page
    end = start + per_page

    # Edge case, pages beyond data
    if start >= total:
        return OffsetPage(data=[], total=total, page=page, per_page=per_page, 
                          total_pages = ((total//per_page) + 1))
    return OffsetPage(
        data=[Post(**p) for p in sorted_posts[start:end]] ,
        total=total,
        page=page,
        per_page=per_page,
        total_pages= ((total//per_page) + 1)
    )

# cursor pagination
@app.get("feed/cursor", response_model=CursorPage)
def get_feed_cursor(
    cursor : Optional[str] = None,
    limit : int = Query(20, ge=1, le=100),
    direction : str = Query("next", pattern="^(next|prev)$")
):
    """
    Advantages:

    - Uses indexed columns (created_at, id) - O(log n)
    - Stable pagination even with new posts
    - Perfect for infinite scroll
    """

    sorted_posts = sorted(
        POST_DB,
        key= lambda x: (x['created_at'], x['id']),
        reverse=True
    )

    if cursor:
        cursor_id , cursor_ts = decode_cursor(cursor)
        
        if direction == "next":
            # post older than cursor
            filtered = [
                p for p in sorted_posts
                if (p['created_at'], p['id']) < (cursor_ts, cursor_id)
            ]
        else:
            # Post newer than cursor
            filtered = [
                p for p in sorted_posts
                if (p['created_at'], p['id']) > (cursor_ts, cursor_id)
            ]
            filtered = filtered[-limit:] #take last N for prev

    else :
        filtered = sorted_posts
    
    # get one extra to check if more exists
    page_data = filtered[:limit]
    has_more = len(filtered) > limit

    # edge case: empty results
    if not page_data