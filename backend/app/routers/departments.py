from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import Department
from app.schemas import DepartmentOut

router = APIRouter(prefix="/api/departments", tags=["departments"])


@router.get("", response_model=list[DepartmentOut])
def list_departments(db: Session = Depends(get_db), user=Depends(get_current_user)):
    rows = db.scalars(select(Department).order_by(Department.name)).all()
    return [DepartmentOut(department_id=d.department_id, code=d.code, name=d.name) for d in rows]
