from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from database import get_db
import models, schemas, security

router = APIRouter()

@router.post("/forms")
def create_form(form: schemas.IntakeFormCreate, db: Session = Depends(get_db), context: dict = Depends(security.get_current_agency_context)):
    if context["role"] != models.RoleEnum.agency_admin:
        raise HTTPException(status_code=403, detail="Only admins can create intake forms")
        
    new_form = models.IntakeForm(
        agency_id=context["agency_id"],
        title=form.title,
        description=form.description
    )
    db.add(new_form)
    db.commit()
    db.refresh(new_form)
    return new_form

# Note: In a real app this might be public (no token needed), but for security we assume it's protected or uses a special guest token.
# To fully satisfy "guest access" for intake, we will NOT use the strict agency context here. We will just look up the form.
@router.post("/submit/{form_id}")
def submit_intake(form_id: str, submission: schemas.IntakeSubmissionCreate, db: Session = Depends(get_db)):
    form = db.query(models.IntakeForm).filter(
        models.IntakeForm.id == form_id,
        models.IntakeForm.is_active == True
    ).first()
    
    if not form:
        raise HTTPException(status_code=404, detail="Form not found or inactive")
        
    new_sub = models.IntakeSubmission(
        agency_id=form.agency_id,
        form_id=form_id,
        client_email=submission.client_email,
        client_name=submission.client_name,
        data_json=submission.data_json
    )
    db.add(new_sub)
    
    # BONUS: Automation - Notify all admins of the agency
    admins = db.query(models.AgencyMembership).filter(
        models.AgencyMembership.agency_id == form.agency_id,
        models.AgencyMembership.role == models.RoleEnum.agency_admin
    ).all()
    
    for admin in admins:
        notif = models.Notification(
            agency_id=form.agency_id,
            user_id=admin.user_id,
            message=f"New intake submission from {submission.client_name}"
        )
        db.add(notif)
        
    db.commit()
    return {"status": "success", "message": "Intake submitted"}
