from pydantic import BaseModel, Field
from fastapi import HTTPException, status, Path
from fastapi import APIRouter, Depends
from models import Todo
from database import SessionLocal
from typing import Annotated
from sqlalchemy.orm import Session

router = APIRouter(tags=["todos"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


db_dependency = Annotated[Session, Depends(get_db)]


class TodoRequest(BaseModel):
    title: str = Field(min_length=3)
    description: str = Field(min_length=3, max_length=100)
    priority: int = Field(gt=0, lt=6)
    complete: bool


class TodoResponse(TodoRequest):
    id: int


@router.get("/")
async def read_all(db: db_dependency):
    return db.query(Todo).all()


@router.get("/todos/{todo_id}", status_code=status.HTTP_200_OK)
async def get_todo_by_id(db: db_dependency, todo_id: int = Path(gt=0)):
    todo = db.get(Todo, todo_id)
    if todo is None:
        raise HTTPException(status_code=404, detail="Todo not found")
    return todo


@router.post("/todos", status_code=status.HTTP_201_CREATED)
async def create_todo(db: db_dependency, body: TodoRequest):
    todo = Todo(**body.model_dump())
    db.add(todo)
    db.commit()
    db.refresh(todo)
    return todo


@router.put(
    "/todos/{todo_id}", status_code=status.HTTP_200_OK, response_model=TodoResponse
)
async def update_todo(
    db: db_dependency, body: TodoRequest, todo_id: int = Path(..., gt=0)
):
    todo = db.get(Todo, todo_id)
    if not todo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Todo not found"
        )
    todo.title = body.title
    todo.description = body.description
    todo.priority = body.priority
    todo.complete = body.complete

    try:
        db.add(todo)
        db.commit()
        db.refresh(todo)
    except Exception:
        db.rollback()
        raise

    return todo


@router.delete("/todos/{todo_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_todo(db: db_dependency, todo_id: int = Path(..., gt=0)):
    todo = db.get(Todo, todo_id)
    if not todo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Todo not found"
        )

    db.delete(todo)
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise
    return "Todo eliminated successfully"
