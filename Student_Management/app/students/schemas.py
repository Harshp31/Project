from pydantic import BaseModel, ConfigDict, EmailStr, Field

#Schema for creating a student
class StudentCreate(BaseModel):
    name: str = Field(
        min_length=2,
        max_length=100
    )
    
    email: EmailStr
    
    course: str = Field(
        min_length=2,
        max_length=100
    )
    
    age: int = Field(
        gt=0,
        le=120
    )
    
#Schema for returning Student Data

class StudentResponse(BaseModel):
    id: int
    name: str
    email: EmailStr
    course: str
    age: int
    
    model_config = ConfigDict(from_attributes=True)