from fastapi import FastAPI, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

from app.database.connection import get_db

app = FastAPI(
    title="Student Management API",
    description="Backend Application to manage student records",
    version="1.0.0"
)   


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