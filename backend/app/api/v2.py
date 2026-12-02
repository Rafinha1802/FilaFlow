"""Versioned HTTP boundary; permission checks remain server-side."""
from fastapi import APIRouter,Depends,Request,Query
from app.v2 import identity as auth, organizations as org
from app.v2 import access,tickets,events
from app.v2 import attendance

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


@router.post('/units/{unit_id}/access-code')
def access_code(unit_id:str,user=Depends(auth.operator_user)):
    return access.issue(unit_id,user)


@router.post('/entry/resolve')
def resolve(data:access.CodeInput,user=Depends(auth.client_user)):
    auth.rate_limit('entry',user['id'],40)
    return access.resolve(data,user)


@router.get('/client/services')
def client_services(user=Depends(auth.client_user)):
    return access.services(user)


@router.get('/client/tickets')
def client_tickets(user=Depends(auth.client_user),limit:int=Query(25,ge=1,le=100),offset:int=Query(0,ge=0),status:str | None=None):
    return tickets.client_list(user,limit,offset,status)


@router.post('/client/tickets',status_code=201)
def client_ticket(data:tickets.ClientTicketInput,user=Depends(auth.client_user)):
    return tickets.client_create(data,user)


@router.get('/operations/units')
def operation_units(user=Depends(auth.operator_user)):
    return tickets.operations_units(user)


@router.get('/operations/state')
def operation_state(service_id:str,user=Depends(auth.operator_user)):
    return tickets.state(service_id,user)


@router.post('/operations/tickets',status_code=201)
def manual_ticket(data:tickets.ManualInput,user=Depends(auth.operator_user)):
    return tickets.manual_create(data,user)


@router.post('/operations/tickets/{ticket_id}/confirm')
def confirm(ticket_id:int,data:tickets.Confirmation,user=Depends(auth.operator_user)):
    return tickets.confirm(ticket_id,data,user)


@router.get('/events')
def read_events(after:int=Query(0,ge=0),user=Depends(auth.current_user)):
    return events.read_events(user,after)


@router.post('/operations/next')
def call_next(data:attendance.NextInput,user=Depends(auth.operator_user)):
    return attendance.call_next(data,user)


@router.post('/operations/tickets/{ticket_id}/finish')
def finish(ticket_id:int,user=Depends(auth.operator_user)):
    return attendance.finish(ticket_id,user)


@router.post('/platform/legacy-tickets/{ticket_id}/resource')
def reconcile(ticket_id:int,data:attendance.ResourceInput,user=Depends(auth.platform_user)):
    return attendance.reconcile(ticket_id,data,user)


@router.patch('/operations/resources/{resource_id}')
def pause(resource_id:str,data:attendance.PauseInput,user=Depends(auth.operator_user)):
    return attendance.pause(resource_id,data,user)


from app.v2 import lifecycle

@router.post('/client/tickets/{ticket_id}/cancel')
def cancel_ticket(ticket_id:int,user=Depends(auth.client_user)):
    return lifecycle.cancel(ticket_id,user)

@router.post('/client/tickets/{ticket_id}/postpone')
def request_postponement(ticket_id:int,user=Depends(auth.client_user)):
    return lifecycle.postpone(ticket_id,user)

@router.post('/operations/postponements/{request_id}/approve')
def approve_postponement(request_id:int,user=Depends(auth.operator_user)):
    return lifecycle.decide(request_id,user,True)

@router.post('/operations/postponements/{request_id}/deny')
def deny_postponement(request_id:int,user=Depends(auth.operator_user)):
    return lifecycle.decide(request_id,user,False)

@router.put('/client/tickets/{ticket_id}/rating')
def rate_ticket(ticket_id:int,data:lifecycle.RatingInput,user=Depends(auth.client_user)):
    return lifecycle.rate(ticket_id,data,user)

@router.get('/client/notifications')
@router.get('/operations/notifications')
def inbox(limit:int=Query(25,ge=1,le=100),offset:int=Query(0,ge=0),user=Depends(auth.current_user)):
    return lifecycle.inbox(user,limit,offset)

@router.post('/notifications/{notification_id}/read')
def read_notification(notification_id:int,user=Depends(auth.current_user)):
    return lifecycle.read_notification(notification_id,user)


@router.get('/client/forecasts')
def forecasts(user=Depends(auth.client_user)):
    from app.services.forecast import build_forecasts
    from app.v2.common import database
    with database() as conn:
        return build_forecasts(conn,user['id'])
