
import os
import secrets
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, Form
from fastapi.responses import HTMLResponse, JSONResponse

# Load environment variables
load_dotenv()

# Create FastAPI application
app = FastAPI()

# Find project directory
BASE_DIR = Path(__file__).resolve().parent

# Read login credentials
DEMO_USERNAME = os.getenv("DEMO_USERNAME")
DEMO_PASSWORD = os.getenv("DEMO_PASSWORD")


# Homepage route
@app.get("/", response_class=HTMLResponse)
def login_page():
    html_file = BASE_DIR / "templates" / "login.html"
    return html_file.read_text(encoding="utf-8")


# Login route
@app.post("/login")
def login(
    username: str = Form(...),
    password: str = Form(...)
):
    try:
        print("DEBUG: Login endpoint reached")
        print("DEBUG: Username received:", username)
        print("DEBUG: Username configured:", DEMO_USERNAME)
        print("DEBUG: Password configured:", bool(DEMO_PASSWORD))

        if not DEMO_USERNAME or not DEMO_PASSWORD:
            return JSONResponse(
                status_code=500,
                content={"message": "Login configuration is missing"}
            )

        username_valid = secrets.compare_digest(
            username, DEMO_USERNAME
        )

        password_valid = secrets.compare_digest(
            password, DEMO_PASSWORD
        )

        if username_valid and password_valid:
            return {"message": "Login successful!"}

        return JSONResponse(
            status_code=401,
            content={"message": "Invalid username or password"}
        )

    except Exception:
        import traceback
        traceback.print_exc()

        return JSONResponse(
            status_code=500,
            content={"message": "Internal server error"}
        )
