from fastapi import FastAPI, HTTPException, Depends, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from . import models, schemas, crud
from .database import engine, get_db

models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Notes API",
    description="A fast, fully-dockerised notes recording API backed by PostgreSQL",
    version="1.0.0",
)


@app.get("/", tags=["Health"])
def root():
    return {"status": "ok", "message": "Notes API is running"}


@app.get("/health", tags=["Health"])
def health_check(db: Session = Depends(get_db)):
    try:
        db.execute(models.text("SELECT 1"))
        return {"status": "healthy", "database": "connected"}
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Database unavailable: {e}")


# ── Notes ────────────────────────────────────────────────────────────────────

@app.post("/notes", response_model=schemas.NoteOut, status_code=201, tags=["Notes"])
def create_note(note: schemas.NoteCreate, db: Session = Depends(get_db)):
    """Create a new note."""
    return crud.create_note(db, note)


@app.get("/notes", response_model=List[schemas.NoteOut], tags=["Notes"])
def list_notes(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    tag: Optional[str] = Query(None, description="Filter by tag"),
    db: Session = Depends(get_db),
):
    """List all notes with optional pagination and tag filter."""
    return crud.get_notes(db, skip=skip, limit=limit, tag=tag)


@app.get("/notes/{note_id}", response_model=schemas.NoteOut, tags=["Notes"])
def get_note(note_id: int, db: Session = Depends(get_db)):
    """Fetch a single note by ID."""
    note = crud.get_note(db, note_id)
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")
    return note


@app.put("/notes/{note_id}", response_model=schemas.NoteOut, tags=["Notes"])
def update_note(note_id: int, payload: schemas.NoteUpdate, db: Session = Depends(get_db)):
    """Update an existing note."""
    note = crud.update_note(db, note_id, payload)
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")
    return note


@app.delete("/notes/{note_id}", status_code=204, tags=["Notes"])
def delete_note(note_id: int, db: Session = Depends(get_db)):
    """Delete a note permanently."""
    if not crud.delete_note(db, note_id):
        raise HTTPException(status_code=404, detail="Note not found")
