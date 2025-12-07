from fastapi import APIRouter
from pydantic import BaseModel
import random

router = APIRouter(prefix="/predict", tags=["inference"])

class Req(BaseModel):
    chat_id: int
    text: str
    use: dict

@router.post("")
async def predict(req: Req):
    res = {}
    for k,v in req.use.items():
        if v:
            res[k] = round(random.uniform(0,1), 3)
    return res
