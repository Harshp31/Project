
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

from app.database.connection import get_db
from app.students.schemas import StudentCreate, StudentResponse
from app.students.services import create_student


router = APIRouter(
    prefix="/students",
    tags=["Students"]
)


@router.post(
    "/",
    response_model=StudentResponse,
    status_code=status.HTTP_201_CREATED
)
async def add_student(
    student_data: StudentCreate,
    db: AsyncSession = Depends(get_db)
):
    try:
        student = await create_student(db, student_data)
        return student

    except IntegrityError:
        await db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A student with this email already exists"
        )
