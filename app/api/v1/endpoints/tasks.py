from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.models import Task, User, UserRole, TaskStatus, TaskPriority
from app.schemas.schemas import TaskCreate, TaskUpdate, TaskOut, TaskListOut
from app.api.deps import get_current_user, get_admin_user

router = APIRouter(prefix="/tasks", tags=["Tasks"])


def _get_task_or_404(task_id: int, db: Session) -> Task:
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


def _check_ownership(task: Task, user: User):
    if user.role != UserRole.admin and task.owner_id != user.id:
        raise HTTPException(status_code=403, detail="Not your task")


@router.post("/", response_model=TaskOut, status_code=201, summary="Create a task")
def create_task(
    payload: TaskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = Task(**payload.model_dump(), owner_id=current_user.id)
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


@router.get("/", response_model=TaskListOut, summary="List my tasks (admin sees all)")
def list_tasks(
    status: Optional[TaskStatus] = Query(None),
    priority: Optional[TaskPriority] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Task)
    if current_user.role != UserRole.admin:
        q = q.filter(Task.owner_id == current_user.id)
    if status:
        q = q.filter(Task.status == status)
    if priority:
        q = q.filter(Task.priority == priority)

    total = q.count()
    tasks = q.offset(skip).limit(limit).all()
    return {"tasks": tasks, "total": total}


@router.get("/{task_id}", response_model=TaskOut, summary="Get a single task")
def get_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = _get_task_or_404(task_id, db)
    _check_ownership(task, current_user)
    return task


@router.put("/{task_id}", response_model=TaskOut, summary="Update a task")
def update_task(
    task_id: int,
    payload: TaskUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = _get_task_or_404(task_id, db)
    _check_ownership(task, current_user)

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(task, field, value)
    db.commit()
    db.refresh(task)
    return task


@router.delete("/{task_id}", status_code=204, summary="Delete a task")
def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = _get_task_or_404(task_id, db)
    _check_ownership(task, current_user)
    db.delete(task)
    db.commit()


# ── Admin only ────────────────────────────────────────────────
@router.get("/admin/all", response_model=TaskListOut, summary="[Admin] All tasks")
def admin_all_tasks(db: Session = Depends(get_db), _: User = Depends(get_admin_user)):
    tasks = db.query(Task).all()
    return {"tasks": tasks, "total": len(tasks)}
