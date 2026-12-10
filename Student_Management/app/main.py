from contextlib import asynccontextmanager


from fastapi import FastAPI, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

from app.database.connection import get_db, engine
from app.database.models import Base, Student
from app.students.routes import router as students_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    
    #Create database tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        
        yield
        
        #Close Database engine when application shuts down 
        await engine.dispose()

app = FastAPI(
    title="Student Management API",
    description="Backend Application to manage student records",
    version="1.0.0"
)   

app.include_router(students_router)

@app.get("/")
async def home():
    return {
        "message": "Welcome to Student Management API"
    }
    
@app.get("/health/db")
async def check_database(
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(text("SELECT 1"))
    
    return {
        "database": "Connected",
        "result": result.scalar()
    }