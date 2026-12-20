
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routes.chat import router as chat_router
from app.routes.upload import router as upload_router
from app.routes.summary import router as summary_router
from app.routes.pdf_chat import router as pdf_chat_router
from app.routes.history import router as history_router

app = FastAPI(
    title="AI Document Intelligence Assistant",
    description="AI-powered PDF Question Answering System",
    version="1.0.0"
)

app.include_router(history_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://ai-document-assistant-one-zeta.vercel.app"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def home():
    return {
        "message": "AI Document Assistant Backend is Running!"
    }

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "project": "AI Document Intelligence Assistant"
    }

app.include_router(chat_router)
app.include_router(upload_router)
app.include_router(summary_router)
app.include_router(pdf_chat_router)