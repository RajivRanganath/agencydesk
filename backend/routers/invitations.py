from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from database import get_db
import models, schemas, security, settings

router = APIRouter()

@router.post("/")
def create_invitation(invite: schemas.InviteCreate, db: Session = Depends(get_db), context: dict = Depends(security.get_current_agency_context)):
    if context["role"] != models.RoleEnum.agency_admin:
        raise HTTPException(status_code=403, detail="Only admins can invite")
        
    if invite.role == models.RoleEnum.client_user:
        client = db.query(models.Client).filter(
            models.Client.id == invite.client_id,
            models.Client.agency_id == context["agency_id"]
        ).first()
        if not client:
            raise HTTPException(status_code=400, detail="A client invite needs a client of this agency")
    elif invite.client_id:
        raise HTTPException(status_code=400, detail="Only client invites can have a client")

    # Check if a pending invite already exists for this email, agency, and client
    existing_invite = db.query(models.Invitation).filter(
        models.Invitation.email == invite.email,
        models.Invitation.agency_id == context["agency_id"],
        models.Invitation.role == invite.role,
        models.Invitation.client_id == invite.client_id,
        models.Invitation.status == "pending"
    ).first()
    
    # "Invite races - resending an invite shouldn't duplicate it"
    if existing_invite:
        return {"status": "success", "message": "Invite already sent", "invitation_id": existing_invite.id}
        
    new_invite = models.Invitation(
        email=invite.email,
        agency_id=context["agency_id"],
        role=invite.role,
        client_id=invite.client_id
    )
    db.add(new_invite)
    db.commit()
    db.refresh(new_invite)
    return {"status": "success", "invitation_id": new_invite.id}

@router.post("/{invitation_id}/accept")
def accept_invitation(invitation_id: str, db: Session = Depends(get_db), current_user: models.User = Depends(security.get_current_user)):
    if settings.DEMO_MODE:
        # Would tie two visitors' private copies of the sample data together
        raise HTTPException(status_code=403, detail="Invitations are turned off in the live demo")

    # Accepts the invite for the logged in user
    invite = db.query(models.Invitation).filter(
        models.Invitation.id == invitation_id,
        models.Invitation.email == current_user.email
    ).first()
    
    if not invite:
        raise HTTPException(status_code=404, detail="Invite not found or email mismatch")
        
    if invite.status == "accepted":
        # "accepting the same invite twice shouldn't create two accounts"
        return {"status": "success", "message": "Already accepted"}
        
    # Create membership
    existing_membership = db.query(models.AgencyMembership).filter(
        models.AgencyMembership.user_id == current_user.id,
        models.AgencyMembership.agency_id == invite.agency_id
    ).first()
    
    if existing_membership:
        # Idempotent handling
        invite.status = "accepted"
        db.commit()
        return {"status": "success", "message": "Membership already exists, invite marked accepted"}
        
    membership = models.AgencyMembership(
        user_id=current_user.id,
        agency_id=invite.agency_id,
        role=invite.role,
        client_id=invite.client_id
    )
    db.add(membership)
    
    invite.status = "accepted"
    db.commit()
    return {"status": "success", "message": "Invite accepted and membership created"}
