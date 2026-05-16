from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os
from app.routes import auth, posts, users, interactions
from app.config import settings

app = FastAPI(title="Social Network API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

os.makedirs(settings.upload_dir, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=settings.upload_dir), name="uploads")

app.include_router(auth.router)
app.include_router(posts.router)
app.include_router(users.router)
app.include_router(interactions.router)

@app.get("/")
async def root():
    return {"message": "Social Network API", "status": "running"}

@app.get("/health")
async def health():
    return {"status": "healthy"}