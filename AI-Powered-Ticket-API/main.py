from uuid import uuid4

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI("Support Ticket API")

class Ticket_Create(BaseModel):
    title: str = Field(min_length=3, max_length=100)
    description: str = Field(min_length=10, max_length=1000)
    
class Ticket_Response(BaseModel):
    id: str
    title: str
    description: str
    
#Temporary in-memory storage for tickets
tickets: dict[str, Ticket_Response] = {}
