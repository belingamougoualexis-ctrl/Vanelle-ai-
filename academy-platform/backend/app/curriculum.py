from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload, with_loader_criteria
from .curriculum_schemas import PathwayPublic
from .db import get_db
from .models import Chapter, Exercise, LearningModule, Lesson, Pathway

router = APIRouter(prefix="/curriculum", tags=["curriculum"])


@router.get("/pathways", response_model=list[PathwayPublic])
def list_published_pathways(
    language_code: str = Query(min_length=3, max_length=3),
    level: str | None = Query(default=None, pattern="^(PRE-A1|A1|A2|B1|B2|C1|C2)$"),
    db: Session = Depends(get_db),
):
    statement = (
        select(Pathway)
        .where(Pathway.language_code == language_code.lower())
        .where(Pathway.publication_status == "PUBLISHED")
        .options(
            selectinload(Pathway.modules)
            .selectinload(LearningModule.chapters)
            .selectinload(Chapter.lessons)
            .selectinload(Lesson.exercises),
            with_loader_criteria(Lesson, Lesson.publication_status == "PUBLISHED"),
        )
        .order_by(Pathway.level.asc(), Pathway.title.asc())
    )
    if level:
        statement = statement.where(Pathway.level == level)
    return db.scalars(statement).all()
