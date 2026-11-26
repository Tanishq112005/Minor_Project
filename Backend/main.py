from fastapi import APIRouter, FastAPI
from Auth.routes import auth_router

app = FastAPI()

health_router = APIRouter()


@health_router.get("/health")
def health_check():
    return {"status": "healthy"}


app.include_router(health_router)
app.include_router(auth_router)

