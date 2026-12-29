
import os
from pathlib import Path
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI, Form
from fastapi.responses import HTMLResponse, JSONResponse
from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError
from pwdlib import PasswordHash

# Load environment variables
load_dotenv()

# Find project directory
BASE_DIR = Path(__file__).resolve().parent

# Read MongoDB configuration
MONGODB_URI = os.getenv("MONGODB_URI")
MONGODB_DATABASE = os.getenv("MONGODB_DATABASE", "login_app")

if not MONGODB_URI:
    raise RuntimeError("MONGODB_URI is not configured")

# Create MongoDB client
client = MongoClient(
    MONGODB_URI,
    serverSelectionTimeoutMS=5000
)

# Select database and collection
db = client[MONGODB_DATABASE]
users_collection = db["users"]

# Password hashing
password_hash = PasswordHash.recommended()


# Verify MongoDB during application startup
@asynccontextmanager
async def lifespan(app: FastAPI):
    client.admin.command("ping")
    users_collection.create_index("username", unique=True)
    print("MongoDB connection successful")

    yield

    client.close()


# Create FastAPI application
app = FastAPI(lifespan=lifespan)


# Homepage route
@app.get("/", response_class=HTMLResponse)
def login_page():
    html_file = BASE_DIR / "templates" / "login.html"
    return html_file.read_text(encoding="utf-8")


# Database health check
@app.get("/db-health")
def database_health():
    try:
        client.admin.command("ping")
        return {"database": "connected"}
    except Exception:
        return JSONResponse(
            status_code=503,
            content={"database": "unavailable"}
        )


# User registration
@app.post("/register")
def register(
    username: str = Form(...),
    password: str = Form(...)
):
    if not username.strip() or not password:
        return JSONResponse(
            status_code=400,
            content={"message": "Username and password are required"}
        )

    if len(password) < 8:
        return JSONResponse(
            status_code=400,
            content={"message": "Password must contain at least 8 characters"}
        )

    hashed_password = password_hash.hash(password)

    try:
        users_collection.insert_one({
            "username": username.strip(),
            "password_hash": hashed_password
        })

        return {"message": "Registration successful"}

    except DuplicateKeyError:
        return JSONResponse(
            status_code=409,
            content={"message": "Username already exists"}
        )


# Login route
@app.post("/login")
def login(
    username: str = Form(...),
    password: str = Form(...)
):
    user = users_collection.find_one({
        "username": username.strip()
    })

    if user is None:
        return JSONResponse(
            status_code=401,
            content={"message": "Invalid username or password"}
        )

    if not password_hash.verify(password, user["password_hash"]):
        return JSONResponse(
            status_code=401,
            content={"message": "Invalid username or password"}
        )

    return {"message": "Login successful!"}
