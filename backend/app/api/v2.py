"""Versioned HTTP boundary; permission checks remain server-side."""
from fastapi import APIRouter,Depends,Request
from app.v2 import identity as auth, organizations as org

router=APIRouter(prefix='/api/v2')

router.post('/auth/register')(auth.register)
router.post('/auth/verify')(auth.verify)
router.post('/auth/forgot')(auth.forgot)
router.post('/auth/reset')(auth.reset)


@router.post('/auth/login')
def login(data:auth.Login,request:Request):
    return auth.login(data,request)


@router.get('/auth/me')
def me(user=Depends(auth.current_user)):
    return {key:user[key] for key in ('id','email','name','contexts')}


@router.post('/auth/invitations/accept')
def accept(data:auth.Accept,credentials=Depends(auth.bearer)):
    return auth.accept(data,credentials)


@router.get('/platform/companies')
def companies(user=Depends(auth.platform_user)):
    return org.companies()


@router.post('/platform/companies',status_code=201)
def provision(data:org.CompanyInput,user=Depends(auth.platform_user)):
    return org.provision(data)


@router.patch('/platform/companies/{company_id}')
def suspend(company_id:str,data:org.CompanyPatch,user=Depends(auth.platform_user)):
    return org.suspend(company_id,data)


@router.get('/management')
def management(user=Depends(auth.operator_user)):
    return org.management(user)


@router.post('/companies/{company_id}/units',status_code=201)
def unit(company_id:str,data:org.UnitInput,user=Depends(auth.operator_user)):
    return org.create_unit(company_id,data,user)


@router.post('/units/{unit_id}/services',status_code=201)
def service(unit_id:str,data:org.ServiceInput,user=Depends(auth.operator_user)):
    return org.create_service(unit_id,data,user)


@router.post('/units/{unit_id}/members',status_code=201)
def invite(unit_id:str,data:org.MemberInput,user=Depends(auth.operator_user)):
    return org.invite(unit_id,data,user)


@router.patch('/units/{unit_id}')
def patch_unit(unit_id:str,data:org.UnitPatch,user=Depends(auth.operator_user)):
    return org.patch_unit(unit_id,data,user)


@router.delete('/units/{unit_id}')
def delete_unit(unit_id:str,user=Depends(auth.operator_user)):
    return org.patch_unit(unit_id,org.UnitPatch(is_active=False),user)


@router.patch('/services/{service_id}')
def patch_service(service_id:str,data:org.ServicePatch,user=Depends(auth.operator_user)):
    return org.patch_service(service_id,data,user)


@router.delete('/services/{service_id}')
def delete_service(service_id:str,user=Depends(auth.operator_user)):
    return org.patch_service(service_id,org.ServicePatch(is_active=False),user)


@router.patch('/units/{unit_id}/members/{account_id}')
def patch_member(unit_id:str,account_id:str,data:org.MemberPatch,user=Depends(auth.operator_user)):
    return org.update_member(unit_id,account_id,data,user)


@router.delete('/units/{unit_id}/members/{account_id}')
def delete_member(unit_id:str,account_id:str,user=Depends(auth.operator_user)):
    return org.update_member(unit_id,account_id,None,user)
