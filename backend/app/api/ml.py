"""Platform-only model review. Never runs training or imports a native model."""
from typing import Annotated

from fastapi import APIRouter,Depends,HTTPException
from pydantic import BaseModel,Field

from app.v2.identity import platform_user
from app.v2.common import database

router=APIRouter(prefix="/api/v2/ml",tags=["Modelos experimentais"])


class Approval(BaseModel):
    reason: str=Field(min_length=8,max_length=500)


def require_platform(conn,user):
    row=conn.execute("SELECT is_platform FROM accounts WHERE id=%s AND is_active",(user["id"],)).fetchone()
    if not row or not row["is_platform"]:
        raise HTTPException(403,"Acesso restrito à plataforma.")


@router.get("/models")
def models(user:Annotated[dict,Depends(platform_user)]):
    with database() as conn:
        require_platform(conn,user)
        return {"models":conn.execute("""SELECT version,company_id,state,feature_schema,metrics,manifest,
            created_at,promoted_at FROM ml_models ORDER BY created_at DESC LIMIT 100""").fetchall()}


@router.post("/models/{version}/promote")
def promote(version:str,data:Approval,user:Annotated[dict,Depends(platform_user)]):
    return _change(version,data,user,False)


@router.post("/models/{version}/rollback")
def rollback(version:str,data:Approval,user:Annotated[dict,Depends(platform_user)]):
    return _change(version,data,user,True)


def _change(version,data,user,rollback):
    from ml.registry import change_active
    with database() as conn:
        require_platform(conn,user)
        try:
            change_active(conn,version,user["id"],data.reason,rollback=rollback)
        except ValueError as error:
            raise HTTPException(409,str(error)) from None
    return {"version":version,"state":"active","manual":True}


@router.get("/jobs")
def jobs(user:Annotated[dict,Depends(platform_user)]):
    with database() as conn:
        require_platform(conn,user)
        return {"jobs":conn.execute("""SELECT id,kind,scope_key,period_key,state,attempts,
            created_at,completed_at,error_code,result FROM ml_jobs ORDER BY id DESC LIMIT 100""").fetchall()}
