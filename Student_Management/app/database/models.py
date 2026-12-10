from sqlalchemy import String, Integer
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

#Base Column for all database models
class Base(DeclarativeBase):
    pass


#Student database model
class Student(Base):
    
    __tablename__ = "students"
    
    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )
    
    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )
    
    email: Mapped[str] = mapped_column(
        String(150),
        unique=True,
        nullable=False,
        index=True
    )
    
    course: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )
    
    age: Mapped[str] = mapped_column(
        Integer,
        nullable=False
    )