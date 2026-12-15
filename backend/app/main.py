from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI
from fastmcp.utilities.lifespan import combine_lifespans

from app.mcp_server import mcp
from app.routers.webhook import router as webhook_router

mcp_app = mcp.http_app(path="/")


@asynccontextmanager
async def app_lifespan(app: FastAPI):
    yield


app = FastAPI(
    title="OpsFlow",
    lifespan=combine_lifespans(app_lifespan, mcp_app.lifespan),
)

api_router = APIRouter(prefix="/api")
api_router.include_router(webhook_router)

app.include_router(api_router)
app.mount("/mcp", mcp_app)


@app.get("/ping")
async def main_test() -> dict[str, str]:
    return {"message": "main is running"}
