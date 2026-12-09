from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from mangum import Mangum

from app.api.routes import health, auth, users, cv, jobs, applications, tailored_cvs

app = FastAPI(
    title="JobFit AI API",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "https://jobfitai.co.za", "https://jobfit-web-green.vercel.app"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(cv.router)
app.include_router(jobs.router)
app.include_router(applications.router)
app.include_router(tailored_cvs.router)

# AWS Lambda handler (Mangum)
handler = Mangum(app, lifespan="off")
