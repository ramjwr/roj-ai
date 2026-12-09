
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.auth import router as auth_router
from api.chat import router as chat_router
from api.feedback import router as feedback_router
from api.documents import router as documents_router

from database.users import init_users_table
from database.memory import init_memory_tables
from database.documents import init_document_tables


app = FastAPI(
    title="RojAI",
    version="0.1"
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def initialize_database():
    # Initialize tables in foreign-key dependency order.
    init_users_table()
    init_memory_tables()
    init_document_tables()


# Register API routers.
app.include_router(chat_router)
app.include_router(feedback_router)
app.include_router(auth_router)
app.include_router(documents_router)


@app.get("/")
def home():
    return {
        "project": "RojAI",
        "status": "Running"
    }
