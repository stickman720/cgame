from fastapi import FastAPI
import uvicorn

from FE.front_router import router as fr
from BE.backend_router import router as br

app = FastAPI()

app.include_router(fr)
app.include_router(br)