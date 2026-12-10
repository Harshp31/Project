
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import Student
from app.students.schemas import StudentCreate


# CREATE
async def create_student(
    db: AsyncSession,
    student_data: StudentCreate
):
    student = Student(**student_data.model_dump())

    db.add(student)
    await db.commit()
    await db.refresh(student)

    return student


# READ ALL
async def get_all_students(db: AsyncSession):
    result = await db.execute(select(Student))

    return result.scalars().all()


# READ ONE
async def get_student_by_id(
    db: AsyncSession,
    student_id: int
):
    result = await db.execute(
        select(Student).where(Student.id == student_id)
    )

    return result.scalar_one_or_none()


# UPDATE
async def update_student(
    db: AsyncSession,
    student: Student,
    update_data: dict
):
    for field, value in update_data.items():
        setattr(student, field, value)

    await db.commit()
    await db.refresh(student)

    return student


# DELETE
async def delete_student(
    db: AsyncSession,
    student: Student
):
    await db.delete(student)
    await db.commit()

    return True
