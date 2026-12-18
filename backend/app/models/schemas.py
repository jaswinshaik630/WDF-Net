from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class ForecastRequest(BaseModel):
    department: str
    months: int = Field(default=6, ge=1, le=24)
    business_growth: float = Field(default=0.0, ge=-100, le=500)
    attrition_rate: float = Field(default=0.0, ge=0, le=100)
    new_projects: int = Field(default=0, ge=0, le=1000)
