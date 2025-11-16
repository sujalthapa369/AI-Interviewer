from fastapi import FastAPI, APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict, EmailStr
from typing import List, Optional
import uuid
from datetime import datetime, timezone, timedelta
from passlib.context import CryptContext
from jose import JWTError, jwt
from emergentintegrations.llm.chat import LlmChat, UserMessage

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# JWT settings
SECRET_KEY = os.environ['SECRET_KEY']
ALGORITHM = os.environ['ALGORITHM']
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.environ['ACCESS_TOKEN_EXPIRE_MINUTES'])

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/token")

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Models
class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None

class User(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    username: str
    email: EmailStr
    disabled: bool = False

class UserInDB(User):
    hashed_password: str

class UserRegister(BaseModel):
    username: str
    email: EmailStr
    password: str

class Task(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    title: str
    description: str = ""
    done: bool = False
    important: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class TaskCreate(BaseModel):
    title: str
    description: str = ""
    done: bool = False
    important: bool = False

class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    done: Optional[bool] = None
    important: Optional[bool] = None

class InterviewSession(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    session_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    current_question: str
    user_answer: Optional[str] = None
    ai_evaluation: Optional[str] = None
    follow_up_question: Optional[str] = None
    is_active: bool = True
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class SessionAnswer(BaseModel):
    answer: str

# Helper functions
def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

async def get_user(username: str):
    user_dict = await db.users.find_one({"username": username}, {"_id": 0})
    if user_dict:
        return UserInDB(**user_dict)
    return None

async def authenticate_user(username: str, password: str):
    user = await get_user(username)
    if not user:
        return False
    if not verify_password(password, user.hashed_password):
        return False
    return user

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user(token: str = Depends(oauth2_scheme)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
        token_data = TokenData(username=username)
    except JWTError:
        raise credentials_exception
    user = await get_user(username=token_data.username)
    if user is None:
        raise credentials_exception
    return user

async def get_current_active_user(current_user: User = Depends(get_current_user)):
    if current_user.disabled:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user


# Health check endpoint
@api_router.get("/")
async def root():
    return {"message": "InterviewAI API", "status": "running"}

# Auth endpoints
@api_router.post("/token", response_model=Token)
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    user = await authenticate_user(form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

@api_router.post("/register", response_model=User)
async def register(user: UserRegister):
    # Check if user already exists
    existing_user = await db.users.find_one({"username": user.username}, {"_id": 0})
    if existing_user:
        raise HTTPException(status_code=400, detail="Username already registered")
    
    existing_email = await db.users.find_one({"email": user.email}, {"_id": 0})
    if existing_email:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Create new user
    hashed_password = get_password_hash(user.password)
    user_obj = UserInDB(
        username=user.username,
        email=user.email,
        hashed_password=hashed_password
    )
    
    doc = user_obj.model_dump()
    await db.users.insert_one(doc)
    
    return User(id=user_obj.id, username=user_obj.username, email=user_obj.email, disabled=user_obj.disabled)

@api_router.get("/me", response_model=User)
async def read_users_me(current_user: User = Depends(get_current_active_user)):
    return current_user

# Task endpoints
@api_router.post("/tasks", response_model=Task)
async def create_task(
    task_data: TaskCreate,
    current_user: User = Depends(get_current_active_user)
):
    task = Task(
        user_id=current_user.id,
        title=task_data.title,
        description=task_data.description,
        done=task_data.done,
        important=task_data.important
    )
    
    doc = task.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    
    await db.tasks.insert_one(doc)
    return task

@api_router.get("/tasks", response_model=List[Task])
async def get_tasks(current_user: User = Depends(get_current_active_user)):
    tasks = await db.tasks.find({"user_id": current_user.id}, {"_id": 0}).to_list(1000)
    
    for task in tasks:
        if isinstance(task['created_at'], str):
            task['created_at'] = datetime.fromisoformat(task['created_at'])
    
    return tasks

@api_router.put("/tasks/{task_id}", response_model=Task)
async def update_task(
    task_id: str,
    task_update: TaskUpdate,
    current_user: User = Depends(get_current_active_user)
):
    existing_task = await db.tasks.find_one({"id": task_id, "user_id": current_user.id}, {"_id": 0})
    if not existing_task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    update_data = {k: v for k, v in task_update.model_dump().items() if v is not None}
    
    if update_data:
        await db.tasks.update_one({"id": task_id}, {"$set": update_data})
    
    updated_task = await db.tasks.find_one({"id": task_id}, {"_id": 0})
    if isinstance(updated_task['created_at'], str):
        updated_task['created_at'] = datetime.fromisoformat(updated_task['created_at'])
    
    return Task(**updated_task)

@api_router.delete("/tasks/{task_id}")
async def delete_task(
    task_id: str,
    current_user: User = Depends(get_current_active_user)
):
    result = await db.tasks.delete_one({"id": task_id, "user_id": current_user.id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Task not found")
    return {"message": "Task deleted successfully"}

# Interview Session endpoints
@api_router.post("/sessions/start", response_model=InterviewSession)
async def start_interview_session(current_user: User = Depends(get_current_active_user)):
    # Check if there's an active session
    active_session = await db.interview_sessions.find_one(
        {"user_id": current_user.id, "is_active": True},
        {"_id": 0}
    )
    
    if active_session:
        if isinstance(active_session['created_at'], str):
            active_session['created_at'] = datetime.fromisoformat(active_session['created_at'])
        if isinstance(active_session['updated_at'], str):
            active_session['updated_at'] = datetime.fromisoformat(active_session['updated_at'])
        return InterviewSession(**active_session)
    
    # Generate first question using AI
    api_key = os.environ.get('EMERGENT_LLM_KEY')
    session_id = str(uuid.uuid4())
    
    chat = LlmChat(
        api_key=api_key,
        session_id=session_id,
        system_message="You are a professional technical interviewer. Your role is to conduct a technical interview by asking relevant questions one at a time. Start with a general question about the candidate's background and experience."
    ).with_model("openai", "gpt-4o")
    
    user_message = UserMessage(
        text="Please start the interview with an opening question about my background and experience."
    )
    
    try:
        first_question = await chat.send_message(user_message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate question: {str(e)}")
    
    # Create new session
    session = InterviewSession(
        user_id=current_user.id,
        session_id=session_id,
        current_question=first_question
    )
    
    doc = session.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    doc['updated_at'] = doc['updated_at'].isoformat()
    
    await db.interview_sessions.insert_one(doc)
    return session

@api_router.post("/sessions/answer", response_model=InterviewSession)
async def submit_answer(
    answer_data: SessionAnswer,
    current_user: User = Depends(get_current_active_user)
):
    # Get active session
    active_session = await db.interview_sessions.find_one(
        {"user_id": current_user.id, "is_active": True},
        {"_id": 0}
    )
    
    if not active_session:
        raise HTTPException(status_code=404, detail="No active session found")
    
    # Initialize chat with session context
    api_key = os.environ.get('EMERGENT_LLM_KEY')
    
    chat = LlmChat(
        api_key=api_key,
        session_id=active_session['session_id'],
        system_message="You are a professional technical interviewer. Evaluate the candidate's answer and provide constructive feedback. Then, based on their answer, ask a relevant follow-up question or move to a new topic. Keep responses concise but informative. After 3-4 questions, you can conclude the interview."
    ).with_model("openai", "gpt-4o")
    
    # Get evaluation and follow-up
    user_message = UserMessage(
        text=f"Previous question: {active_session['current_question']}\n\nCandidate's answer: {answer_data.answer}\n\nPlease evaluate this answer and provide your next question. If this is the 4th or 5th question, you may conclude the interview with final feedback."
    )
    
    try:
        ai_response = await chat.send_message(user_message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get AI response: {str(e)}")
    
    # Parse AI response - split into evaluation and follow-up
    # For simplicity, we'll treat the entire response as combined evaluation + follow-up
    response_parts = ai_response.split("\n\n", 1)
    
    if "interview" in ai_response.lower() and "conclud" in ai_response.lower():
        # Interview concluded
        await db.interview_sessions.update_one(
            {"session_id": active_session['session_id']},
            {
                "$set": {
                    "user_answer": answer_data.answer,
                    "ai_evaluation": ai_response,
                    "follow_up_question": None,
                    "is_active": False,
                    "updated_at": datetime.now(timezone.utc).isoformat()
                }
            }
        )
    else:
        # Continue interview
        evaluation = response_parts[0] if len(response_parts) > 1 else "Good answer."
        follow_up = response_parts[1] if len(response_parts) > 1 else ai_response
        
        await db.interview_sessions.update_one(
            {"session_id": active_session['session_id']},
            {
                "$set": {
                    "user_answer": answer_data.answer,
                    "ai_evaluation": evaluation,
                    "current_question": follow_up,
                    "follow_up_question": follow_up,
                    "updated_at": datetime.now(timezone.utc).isoformat()
                }
            }
        )
    
    # Return updated session
    updated_session = await db.interview_sessions.find_one(
        {"session_id": active_session['session_id']},
        {"_id": 0}
    )
    
    if isinstance(updated_session['created_at'], str):
        updated_session['created_at'] = datetime.fromisoformat(updated_session['created_at'])
    if isinstance(updated_session['updated_at'], str):
        updated_session['updated_at'] = datetime.fromisoformat(updated_session['updated_at'])
    
    return InterviewSession(**updated_session)

@api_router.get("/sessions/active", response_model=Optional[InterviewSession])
async def get_active_session(current_user: User = Depends(get_current_active_user)):
    active_session = await db.interview_sessions.find_one(
        {"user_id": current_user.id, "is_active": True},
        {"_id": 0}
    )
    
    if not active_session:
        return None
    
    if isinstance(active_session['created_at'], str):
        active_session['created_at'] = datetime.fromisoformat(active_session['created_at'])
    if isinstance(active_session['updated_at'], str):
        active_session['updated_at'] = datetime.fromisoformat(active_session['updated_at'])
    
    return InterviewSession(**active_session)

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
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