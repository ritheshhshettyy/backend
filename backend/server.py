from fastapi import FastAPI, APIRouter, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timedelta
from passlib.context import CryptContext
import jwt


ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI(title="Temple Management API", version="1.0.0")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Security
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()
SECRET_KEY = "your-secret-key-change-in-production"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# Define Models
class StatusCheck(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    client_name: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)

class StatusCheckCreate(BaseModel):
    client_name: str

# User Models
class UserRole(BaseModel):
    ADMIN: str = "admin"
    USER: str = "user"

class User(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    email: EmailStr
    phone: str
    role: str = "user"  # admin or user
    is_active: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class UserCreate(BaseModel):
    name: str
    email: EmailStr
    phone: str
    password: str
    role: str = "user"

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: str
    name: str
    email: EmailStr
    phone: str
    role: str
    is_active: bool
    created_at: datetime

class Token(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse

# Temple Models
class Temple(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    location: str
    description: str
    images: List[str] = []
    timings: Dict[str, str] = {}  # e.g., {"morning": "6:00 AM - 12:00 PM", "evening": "4:00 PM - 9:00 PM"}
    contact_phone: Optional[str] = None
    contact_email: Optional[str] = None
    facilities: List[str] = []
    is_active: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class TempleCreate(BaseModel):
    name: str
    location: str
    description: str
    images: List[str] = []
    timings: Dict[str, str] = {}
    contact_phone: Optional[str] = None
    contact_email: Optional[str] = None
    facilities: List[str] = []

class TempleUpdate(BaseModel):
    name: Optional[str] = None
    location: Optional[str] = None
    description: Optional[str] = None
    images: Optional[List[str]] = None
    timings: Optional[Dict[str, str]] = None
    contact_phone: Optional[str] = None
    contact_email: Optional[str] = None
    facilities: Optional[List[str]] = None
    is_active: Optional[bool] = None

# Event Models
class Event(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    temple_id: str
    name: str
    description: str
    date: datetime
    duration_hours: int = 1
    images: List[str] = []
    max_attendees: Optional[int] = None
    current_attendees: int = 0
    requirements: List[str] = []
    is_active: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class EventCreate(BaseModel):
    temple_id: str
    name: str
    description: str
    date: datetime
    duration_hours: int = 1
    images: List[str] = []
    max_attendees: Optional[int] = None
    requirements: List[str] = []

class EventUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    date: Optional[datetime] = None
    duration_hours: Optional[int] = None
    images: Optional[List[str]] = None
    max_attendees: Optional[int] = None
    requirements: Optional[List[str]] = None
    is_active: Optional[bool] = None

# Donation Models
class Donation(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: Optional[str] = None  # Anonymous donations allowed
    temple_id: str
    amount: float
    currency: str = "INR"
    method: str  # "card", "cash", "upi", "bank_transfer"
    transaction_id: Optional[str] = None
    receipt_url: Optional[str] = None
    message: Optional[str] = None
    donor_name: Optional[str] = None  # For anonymous donations
    donor_email: Optional[str] = None
    is_anonymous: bool = False
    status: str = "pending"  # "pending", "completed", "failed"
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class DonationCreate(BaseModel):
    temple_id: str
    amount: float
    currency: str = "INR"
    method: str
    message: Optional[str] = None
    donor_name: Optional[str] = None
    donor_email: Optional[str] = None
    is_anonymous: bool = False

class DonationUpdate(BaseModel):
    transaction_id: Optional[str] = None
    receipt_url: Optional[str] = None
    status: Optional[str] = None

# Booking Models
class Booking(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    event_id: Optional[str] = None  # For event bookings
    temple_id: str
    booking_type: str  # "event", "visit", "pooja"
    date: datetime
    duration_hours: int = 1
    attendees_count: int = 1
    special_requirements: List[str] = []
    contact_phone: str
    status: str = "confirmed"  # "confirmed", "cancelled", "completed"
    notes: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class BookingCreate(BaseModel):
    event_id: Optional[str] = None
    temple_id: str
    booking_type: str
    date: datetime
    duration_hours: int = 1
    attendees_count: int = 1
    special_requirements: List[str] = []
    contact_phone: str
    notes: Optional[str] = None

class BookingUpdate(BaseModel):
    date: Optional[datetime] = None
    duration_hours: Optional[int] = None
    attendees_count: Optional[int] = None
    special_requirements: Optional[List[str]] = None
    contact_phone: Optional[str] = None
    status: Optional[str] = None
    notes: Optional[str] = None

# Utility functions
def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise credentials_exception
    except jwt.PyJWTError:
        raise credentials_exception
    
    user = await db.users.find_one({"id": user_id})
    if user is None:
        raise credentials_exception
    return User(**user)

async def get_admin_user(current_user: User = Depends(get_current_user)):
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    return current_user

# Add your routes to the router instead of directly to app
@api_router.get("/")
async def root():
    return {"message": "Temple Management API is running"}

@api_router.post("/status", response_model=StatusCheck)
async def create_status_check(input: StatusCheckCreate):
    status_dict = input.dict()
    status_obj = StatusCheck(**status_dict)
    _ = await db.status_checks.insert_one(status_obj.dict())
    return status_obj

@api_router.get("/status", response_model=List[StatusCheck])
async def get_status_checks():
    status_checks = await db.status_checks.find().to_list(1000)
    return [StatusCheck(**status_check) for status_check in status_checks]

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
