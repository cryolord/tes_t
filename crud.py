from typing import List, Optional
from sqlalchemy.orm import Session
from . import models, schemas


def create_note(db: Session, note: schemas.NoteCreate) -> models.Note:
    db_note = models.Note(**note.model_dump())
    db.add(db_note)
    db.commit()
    db.refresh(db_note)
    return db_note


def get_note(db: Session, note_id: int) -> Optional[models.Note]:
    return db.query(models.Note).filter(models.Note.id == note_id).first()


def get_notes(
    db: Session,
    skip: int = 0,
    limit: int = 20,
    tag: Optional[str] = None,
) -> List[models.Note]:
    q = db.query(models.Note)
    if tag:
        q = q.filter(models.Note.tag == tag)
    return q.order_by(models.Note.created_at.desc()).offset(skip).limit(limit).all()


def update_note(
    db: Session, note_id: int, payload: schemas.NoteUpdate
) -> Optional[models.Note]:
    note = get_note(db, note_id)
    if not note:
        return None
    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(note, field, value)
    db.commit()
    db.refresh(note)
    return note


def delete_note(db: Session, note_id: int) -> bool:
    note = get_note(db, note_id)
    if not note:
        return False
    db.delete(note)
    db.commit()
    return True
