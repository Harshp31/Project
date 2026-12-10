
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import Student
from app.students.schemas import StudentCreate


async def create_student(
    db: AsyncSession,
    student_data: StudentCreate
):
    # Convert Pydantic data into a SQLAlchemy object
    student = Student(**student_data.model_dump())

    # Add object to the database session
    db.add(student)

    # Save changes in PostgreSQL
    await db.commit()

    # Fetch generated values, including student ID
    await db.refresh(student)

    return student
