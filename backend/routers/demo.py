from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

import schemas, settings
from database import get_db
from demo import DEMO_ACCOUNTS, open_sandbox
from routers.auth import login_response

router = APIRouter()

@router.get("")
def demo_accounts():
    """Tells the sign-in page which demo buttons to show. Empty outside demo mode."""
    return {"accounts": DEMO_ACCOUNTS if settings.DEMO_MODE else []}

@router.post("/login", response_model=schemas.DemoLoginResponse)
def demo_login(body: schemas.DemoLogin, db: Session = Depends(get_db)):
    """Sign in without a password, to a copy of the sample data that only this visitor can reach."""
    if not settings.DEMO_MODE or body.account not in [a["account"] for a in DEMO_ACCOUNTS]:
        raise HTTPException(status_code=404, detail="No such demo account")
    sandbox, user = open_sandbox(db, body.account, body.sandbox, body.today)
    return {**login_response(db, user), "sandbox": sandbox.id}
