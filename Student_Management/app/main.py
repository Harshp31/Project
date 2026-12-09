from fastapi import FastAPI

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