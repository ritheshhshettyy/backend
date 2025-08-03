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
    hashed_password: str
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


# Authentication Routes
@api_router.post("/auth/register", response_model=UserResponse)
async def register_user(user_data: UserCreate):
    # Check if user already exists
    existing_user = await db.users.find_one({"email": user_data.email})
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Hash password and create user
    hashed_password = get_password_hash(user_data.password)
    user_dict = user_data.dict()
    user_dict.pop("password")
    user_dict["hashed_password"] = hashed_password
    
    user = User(**user_dict)
    await db.users.insert_one(user.dict())
    
    return UserResponse(**user.dict())

@api_router.post("/auth/login", response_model=Token)
async def login_user(user_credentials: UserLogin):
    user = await db.users.find_one({"email": user_credentials.email})
    if not user or not verify_password(user_credentials.password, user["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    if not user["is_active"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Inactive user"
        )
    
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user["id"]}, expires_delta=access_token_expires
    )
    
    user_response = UserResponse(**user)
    return Token(access_token=access_token, token_type="bearer", user=user_response)

@api_router.get("/auth/me", response_model=UserResponse)
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    return UserResponse(**current_user.dict())

# Temple Routes
@api_router.post("/temples", response_model=Temple)
async def create_temple(temple_data: TempleCreate, current_user: User = Depends(get_admin_user)):
    temple = Temple(**temple_data.dict())
    await db.temples.insert_one(temple.dict())
    return temple

@api_router.get("/temples", response_model=List[Temple])
async def get_temples(skip: int = 0, limit: int = 100):
    temples = await db.temples.find({"is_active": True}).skip(skip).limit(limit).to_list(limit)
    return [Temple(**temple) for temple in temples]

@api_router.get("/temples/{temple_id}", response_model=Temple)
async def get_temple(temple_id: str):
    temple = await db.temples.find_one({"id": temple_id, "is_active": True})
    if not temple:
        raise HTTPException(status_code=404, detail="Temple not found")
    return Temple(**temple)

@api_router.put("/temples/{temple_id}", response_model=Temple)
async def update_temple(temple_id: str, temple_update: TempleUpdate, current_user: User = Depends(get_admin_user)):
    temple = await db.temples.find_one({"id": temple_id})
    if not temple:
        raise HTTPException(status_code=404, detail="Temple not found")
    
    update_data = temple_update.dict(exclude_unset=True)
    update_data["updated_at"] = datetime.utcnow()
    
    await db.temples.update_one({"id": temple_id}, {"$set": update_data})
    updated_temple = await db.temples.find_one({"id": temple_id})
    return Temple(**updated_temple)

@api_router.delete("/temples/{temple_id}")
async def delete_temple(temple_id: str, current_user: User = Depends(get_admin_user)):
    temple = await db.temples.find_one({"id": temple_id})
    if not temple:
        raise HTTPException(status_code=404, detail="Temple not found")
    
    await db.temples.update_one({"id": temple_id}, {"$set": {"is_active": False, "updated_at": datetime.utcnow()}})
    return {"message": "Temple deleted successfully"}

# Event Routes
@api_router.post("/events", response_model=Event)
async def create_event(event_data: EventCreate, current_user: User = Depends(get_admin_user)):
    # Verify temple exists
    temple = await db.temples.find_one({"id": event_data.temple_id, "is_active": True})
    if not temple:
        raise HTTPException(status_code=400, detail="Temple not found")
    
    event = Event(**event_data.dict())
    await db.events.insert_one(event.dict())
    return event

@api_router.get("/events", response_model=List[Event])
async def get_events(temple_id: Optional[str] = None, skip: int = 0, limit: int = 100):
    query = {"is_active": True}
    if temple_id:
        query["temple_id"] = temple_id
    
    events = await db.events.find(query).skip(skip).limit(limit).to_list(limit)
    return [Event(**event) for event in events]

@api_router.get("/events/{event_id}", response_model=Event)
async def get_event(event_id: str):
    event = await db.events.find_one({"id": event_id, "is_active": True})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    return Event(**event)

@api_router.put("/events/{event_id}", response_model=Event)
async def update_event(event_id: str, event_update: EventUpdate, current_user: User = Depends(get_admin_user)):
    event = await db.events.find_one({"id": event_id})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    update_data = event_update.dict(exclude_unset=True)
    update_data["updated_at"] = datetime.utcnow()
    
    await db.events.update_one({"id": event_id}, {"$set": update_data})
    updated_event = await db.events.find_one({"id": event_id})
    return Event(**updated_event)

@api_router.delete("/events/{event_id}")
async def delete_event(event_id: str, current_user: User = Depends(get_admin_user)):
    event = await db.events.find_one({"id": event_id})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    await db.events.update_one({"id": event_id}, {"$set": {"is_active": False, "updated_at": datetime.utcnow()}})
    return {"message": "Event deleted successfully"}

# Donation Routes
@api_router.post("/donations", response_model=Donation)
async def create_donation(donation_data: DonationCreate, current_user: Optional[User] = Depends(get_current_user)):
    # Verify temple exists
    temple = await db.temples.find_one({"id": donation_data.temple_id, "is_active": True})
    if not temple:
        raise HTTPException(status_code=400, detail="Temple not found")
    
    donation_dict = donation_data.dict()
    if current_user and not donation_data.is_anonymous:
        donation_dict["user_id"] = current_user.id
    
    donation = Donation(**donation_dict)
    await db.donations.insert_one(donation.dict())
    return donation

@api_router.get("/donations", response_model=List[Donation])
async def get_donations(temple_id: Optional[str] = None, skip: int = 0, limit: int = 100, current_user: User = Depends(get_admin_user)):
    query = {}
    if temple_id:
        query["temple_id"] = temple_id
        
    donations = await db.donations.find(query).skip(skip).limit(limit).to_list(limit)
    return [Donation(**donation) for donation in donations]

@api_router.get("/donations/my", response_model=List[Donation])
async def get_my_donations(current_user: User = Depends(get_current_user)):
    donations = await db.donations.find({"user_id": current_user.id}).to_list(1000)
    return [Donation(**donation) for donation in donations]

@api_router.put("/donations/{donation_id}", response_model=Donation)
async def update_donation(donation_id: str, donation_update: DonationUpdate, current_user: User = Depends(get_admin_user)):
    donation = await db.donations.find_one({"id": donation_id})
    if not donation:
        raise HTTPException(status_code=404, detail="Donation not found")
    
    update_data = donation_update.dict(exclude_unset=True)
    update_data["updated_at"] = datetime.utcnow()
    
    await db.donations.update_one({"id": donation_id}, {"$set": update_data})
    updated_donation = await db.donations.find_one({"id": donation_id})
    return Donation(**updated_donation)

# Booking Routes
@api_router.post("/bookings", response_model=Booking)
async def create_booking(booking_data: BookingCreate, current_user: User = Depends(get_current_user)):
    # Verify temple exists
    temple = await db.temples.find_one({"id": booking_data.temple_id, "is_active": True})
    if not temple:
        raise HTTPException(status_code=400, detail="Temple not found")
    
    # If event booking, verify event exists and has capacity
    if booking_data.event_id:
        event = await db.events.find_one({"id": booking_data.event_id, "is_active": True})
        if not event:
            raise HTTPException(status_code=400, detail="Event not found")
        
        if event.get("max_attendees") and event.get("current_attendees", 0) + booking_data.attendees_count > event["max_attendees"]:
            raise HTTPException(status_code=400, detail="Event is full")
    
    booking_dict = booking_data.dict()
    booking_dict["user_id"] = current_user.id
    
    booking = Booking(**booking_dict)
    await db.bookings.insert_one(booking.dict())
    
    # Update event attendees count if it's an event booking
    if booking_data.event_id:
        await db.events.update_one(
            {"id": booking_data.event_id},
            {"$inc": {"current_attendees": booking_data.attendees_count}}
        )
    
    return booking

@api_router.get("/bookings", response_model=List[Booking])
async def get_bookings(temple_id: Optional[str] = None, skip: int = 0, limit: int = 100, current_user: User = Depends(get_admin_user)):
    query = {}
    if temple_id:
        query["temple_id"] = temple_id
    
    bookings = await db.bookings.find(query).skip(skip).limit(limit).to_list(limit)
    return [Booking(**booking) for booking in bookings]

@api_router.get("/bookings/my", response_model=List[Booking])
async def get_my_bookings(current_user: User = Depends(get_current_user)):
    bookings = await db.bookings.find({"user_id": current_user.id}).to_list(1000)
    return [Booking(**booking) for booking in bookings]

@api_router.put("/bookings/{booking_id}", response_model=Booking)
async def update_booking(booking_id: str, booking_update: BookingUpdate, current_user: User = Depends(get_current_user)):
    booking = await db.bookings.find_one({"id": booking_id})
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    
    # Users can only update their own bookings, admins can update any
    if current_user.role != "admin" and booking["user_id"] != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to update this booking")
    
    update_data = booking_update.dict(exclude_unset=True)
    update_data["updated_at"] = datetime.utcnow()
    
    await db.bookings.update_one({"id": booking_id}, {"$set": update_data})
    updated_booking = await db.bookings.find_one({"id": booking_id})
    return Booking(**updated_booking)

@api_router.delete("/bookings/{booking_id}")
async def cancel_booking(booking_id: str, current_user: User = Depends(get_current_user)):
    booking = await db.bookings.find_one({"id": booking_id})
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    
    # Users can only cancel their own bookings, admins can cancel any
    if current_user.role != "admin" and booking["user_id"] != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to cancel this booking")
    
    # Update booking status to cancelled
    await db.bookings.update_one({"id": booking_id}, {"$set": {"status": "cancelled", "updated_at": datetime.utcnow()}})
    
    # Decrease event attendees count if it was an event booking
    if booking.get("event_id"):
        await db.events.update_one(
            {"id": booking["event_id"]},
            {"$inc": {"current_attendees": -booking["attendees_count"]}}
        )
    
    return {"message": "Booking cancelled successfully"}

# Dashboard/Stats Routes (Admin only)
@api_router.get("/admin/stats")
async def get_admin_stats(current_user: User = Depends(get_admin_user)):
    total_temples = await db.temples.count_documents({"is_active": True})
    total_events = await db.events.count_documents({"is_active": True})
    total_users = await db.users.count_documents({"is_active": True})
    total_bookings = await db.bookings.count_documents({})
    total_donations = await db.donations.count_documents({})
    
    # Calculate total donation amount
    donation_pipeline = [
        {"$match": {"status": "completed"}},
        {"$group": {"_id": None, "total_amount": {"$sum": "$amount"}}}
    ]
    donation_result = await db.donations.aggregate(donation_pipeline).to_list(1)
    total_donation_amount = donation_result[0]["total_amount"] if donation_result else 0
    
    return {
        "total_temples": total_temples,
        "total_events": total_events,
        "total_users": total_users,
        "total_bookings": total_bookings,
        "total_donations": total_donations,
        "total_donation_amount": total_donation_amount
    }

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
