from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.auth import get_current_active_user
from app.models import User
from app.schemas import Invoice as InvoiceSchema, InvoiceCreate, InvoiceUpdate
from app.services.invoice_service import invoice_service

router = APIRouter(prefix="/invoices", tags=["invoices"])

@router.post("/", response_model=InvoiceSchema)
def create_invoice(
    invoice: InvoiceCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Create a new invoice"""
    try:
        new_invoice = invoice_service.create_invoice(invoice, current_user, db)
        return new_invoice
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/", response_model=List[InvoiceSchema])
def get_invoices(
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get all invoices for current user"""
    invoices = invoice_service.get_user_invoices(current_user, db, skip, limit)
    return invoices

@router.get("/{invoice_id}", response_model=InvoiceSchema)
def get_invoice(
    invoice_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get specific invoice"""
    invoice = invoice_service.get_invoice(invoice_id, current_user, db)
    if not invoice:
        raise HTTPException(status_code=404, detail="Faktura nije pronađena")
    return invoice

@router.put("/{invoice_id}", response_model=InvoiceSchema)
def update_invoice(
    invoice_id: int,
    invoice_update: InvoiceUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Update invoice"""
    invoice = invoice_service.update_invoice(invoice_id, invoice_update, current_user, db)
    if not invoice:
        raise HTTPException(status_code=404, detail="Faktura nije pronađena")
    return invoice

@router.delete("/{invoice_id}")
def delete_invoice(
    invoice_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Delete invoice"""
    success = invoice_service.delete_invoice(invoice_id, current_user, db)
    if not success:
        raise HTTPException(status_code=404, detail="Faktura nije pronađena")
    return {"message": "Faktura je uspešno obrisana"}

@router.post("/{invoice_id}/generate-pdf")
def generate_pdf_invoice(
    invoice_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Generate PDF for invoice"""
    invoice = invoice_service.get_invoice(invoice_id, current_user, db)
    if not invoice:
        raise HTTPException(status_code=404, detail="Faktura nije pronađena")
    
    try:
        pdf_path = invoice_service.generate_pdf_invoice(invoice, current_user)
        invoice.pdf_path = pdf_path
        db.commit()
        return {"message": "PDF faktura je uspešno generisana", "pdf_path": pdf_path}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Greška pri generisanju PDF-a: {str(e)}")

@router.post("/{invoice_id}/send")
async def send_invoice(
    invoice_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Send invoice via email"""
    invoice = invoice_service.get_invoice(invoice_id, current_user, db)
    if not invoice:
        raise HTTPException(status_code=404, detail="Faktura nije pronađena")
    
    try:
        success = await invoice_service.send_invoice_email(invoice, current_user, db)
        if success:
            return {"message": "Faktura je uspešno poslata"}
        else:
            raise HTTPException(status_code=500, detail="Greška pri slanju fakture")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{invoice_id}/download")
def download_invoice_pdf(
    invoice_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Download invoice PDF"""
    invoice = invoice_service.get_invoice(invoice_id, current_user, db)
    if not invoice:
        raise HTTPException(status_code=404, detail="Faktura nije pronađena")
    
    if not invoice.pdf_path:
        raise HTTPException(status_code=404, detail="PDF faktura nije generisana")
    
    # This would typically return a file response
    # For now, return the path
    return {"pdf_path": invoice.pdf_path}


