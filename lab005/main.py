from typing import Annotated
from fastapi import FastAPI, Header
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from orders import Orders

app = FastAPI(title="Orders integration lab", version="1.0")
store = Orders()


class OrderInput(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    sku: str = Field(pattern="^[A-Z0-9-]{1,32}$")
    quantity: int = Field(ge=1, le=100)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/v1/orders", status_code=201, responses={
    200: {"description": "Replay"}, 400: {"description": "Invalid key"},
    409: {"description": "Key reused with different content"}})
def create(order: OrderInput, idempotency_key: Annotated[str | None, Header()] = None):
    status, data = store.create(order.model_dump(), idempotency_key)
    return JSONResponse(data, status_code=status)


@app.get("/v1/orders/{uid}", responses={404: {"description": "Unknown order"}})
def lookup(uid: str):
    status, data = store.get(uid)
    return JSONResponse(data, status_code=status)
