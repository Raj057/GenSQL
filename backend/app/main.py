from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.register import router as register_router
from app.api.generate import router as generate_router
from app.api.debug import router as debug_router  
from app.api.schema import router as schema_router


app = FastAPI(title="text2sql")

# ⭐ Add CORS here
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

app.include_router(register_router)
app.include_router(generate_router)
app.include_router(debug_router, prefix="/debug")
app.include_router(schema_router)
