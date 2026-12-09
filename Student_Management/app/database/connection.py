from sqlalchemy.ext.asyncio import(
    create_async_engine,
    async_sessionmaker,
    AsyncSession
)

from app.core.config import settings


#Create database engine 
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=True,
    pool_pre_ping=True
)

#Create Session factory: This create a factory that produces asynchronous database session
SessionLocal = async_sessionmaker(
    bind=engine, #connects sessions to our database engine
    class_=AsyncSession,
    expire_on_commit=False 
)

#Database dependency
async def get_db():
    
    async with SessionLocal() as session:
        yield session #Yield provides that session to the endpoint