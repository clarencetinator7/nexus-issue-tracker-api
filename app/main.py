from fastapi import FastAPI;
from app.core.exceptions import register_exception_handlers

app = FastAPI()

register_exception_handlers(app)

@app.get("/")
async def root():
    return {"message": "Hello World"}