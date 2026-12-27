from datetime import datetime
from pydantic import BaseModel, ConfigDict


class ExercisePublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    order_index: int
    kind: str
    prompt: str
    options: list | None
    explanation: str


class LessonPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    order_index: int
    title: str
    objective: str
    explanation: str
    examples: list
    content_version: int
    exercises: list[ExercisePublic]


class ChapterPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    order_index: int
    title: str
    lessons: list[LessonPublic]


class ModulePublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    order_index: int
    title: str
    description: str | None
    chapters: list[ChapterPublic]


class PathwayPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    language_code: str
    level: str
    title: str
    version: int
    modules: list[ModulePublic]
