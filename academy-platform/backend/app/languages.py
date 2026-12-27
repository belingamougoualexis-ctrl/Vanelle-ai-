from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload
from .db import get_db
from .language_schemas import LanguageResponse
from .models import Language

router = APIRouter(prefix="/languages", tags=["language catalog"])


@router.get("", response_model=list[LanguageResponse])
def list_languages(
    search: str | None = Query(default=None, min_length=1, max_length=120),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    statement = (
        select(Language)
        .where(Language.publication_status == "PUBLISHED")
        .options(selectinload(Language.capabilities))
        .order_by(Language.name.asc())
        .limit(limit)
        .offset(offset)
    )
    if search:
        statement = statement.where(Language.name.ilike(f"%{search.strip()}%"))
    return db.scalars(statement).all()
