import os
import uuid
from datetime import datetime
from typing import List, Optional
from fastapi import HTTPException
from sqlalchemy.orm import Session
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT, TA_LEFT, TA_CENTER
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders

from app.models import Invoice, User
from app.schemas import InvoiceCreate, InvoiceUpdate
from app.config import settings

class InvoiceService:
    def __init__(self):
        os.makedirs(settings.upload_dir, exist_ok=True)
    
    def create_invoice(self, invoice_data: InvoiceCreate, user: User, db: Session) -> Invoice:
        """Create new invoice"""
        # Generate unique invoice number
        invoice_number = f"INV-{datetime.now().strftime('%Y%m%d')}-{str(uuid.uuid4())[:8].upper()}"
        
        db_invoice = Invoice(
            **invoice_data.dict(),
            invoice_number=invoice_number,
            user_id=user.id
        )
        
        db.add(db_invoice)
        db.commit()
        db.refresh(db_invoice)
        
        return db_invoice
    
    def get_user_invoices(self, user: User, db: Session, skip: int = 0, limit: int = 100) -> List[Invoice]:
        """Get all invoices for a user"""
        return db.query(Invoice).filter(Invoice.user_id == user.id).offset(skip).limit(limit).all()
    
    def get_invoice(self, invoice_id: int, user: User, db: Session) -> Optional[Invoice]:
        """Get specific invoice by ID"""
        return db.query(Invoice).filter(
            Invoice.id == invoice_id,
            Invoice.user_id == user.id
        ).first()
    
    def update_invoice(
        self, 
        invoice_id: int, 
        invoice_update: InvoiceUpdate, 
        user: User, 
        db: Session
    ) -> Optional[Invoice]:
        """Update invoice"""
        invoice = self.get_invoice(invoice_id, user, db)
        if not invoice:
            return None
        
        update_data = invoice_update.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(invoice, field, value)
        
        db.commit()
        db.refresh(invoice)
        return invoice
    
    def delete_invoice(self, invoice_id: int, user: User, db: Session) -> bool:
        """Delete invoice"""
        invoice = self.get_invoice(invoice_id, user, db)
        if not invoice:
            return False
        
        # Delete PDF file if exists
        if invoice.pdf_path and os.path.exists(invoice.pdf_path):
            try:
                os.remove(invoice.pdf_path)
            except Exception:
                pass
        
        db.delete(invoice)
        db.commit()
        return True
    
    def generate_pdf_invoice(self, invoice: Invoice, user: User) -> str:
        """Generate PDF invoice"""
        # Create PDF file path
        pdf_filename = f"invoice_{invoice.invoice_number}.pdf"
        pdf_path = os.path.join(settings.upload_dir, pdf_filename)
        
        # Create PDF document
        doc = SimpleDocTemplate(pdf_path, pagesize=A4)
        styles = getSampleStyleSheet()
        story = []
        
        # Custom styles
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            spaceAfter=30,
            alignment=TA_CENTER
        )
        
        header_style = ParagraphStyle(
            'Header',
            parent=styles['Heading2'],
            fontSize=14,
            spaceAfter=12
        )
        
        normal_style = styles['Normal']
        
        # Title
        story.append(Paragraph("FAKTURA", title_style))
        story.append(Spacer(1, 20))
        
        # Invoice details
        story.append(Paragraph(f"Broj fakture: {invoice.invoice_number}", header_style))
        story.append(Paragraph(f"Datum: {invoice.created_at.strftime('%d.%m.%Y')}", normal_style))
        story.append(Spacer(1, 20))
        
        # Client information
        story.append(Paragraph("Podaci o klijentu:", header_style))
        story.append(Paragraph(f"Ime: {invoice.client_name}", normal_style))
        story.append(Paragraph(f"Email: {invoice.client_email}", normal_style))
        story.append(Spacer(1, 20))
        
        # Invoice items
        story.append(Paragraph("Detalji usluge:", header_style))
        
        # Create table for invoice items
        data = [
            ['Opis', 'Iznos'],
            [invoice.description, f"{invoice.amount:.2f} {invoice.currency}"]
        ]
        
        table = Table(data, colWidths=[4*inch, 1.5*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        story.append(table)
        story.append(Spacer(1, 20))
        
        # Total
        story.append(Paragraph(f"Ukupan iznos: {invoice.amount:.2f} {invoice.currency}", header_style))
        
        # Footer
        story.append(Spacer(1, 30))
        story.append(Paragraph(f"Izdavač: {user.full_name}", normal_style))
        story.append(Paragraph(f"Email: {user.email}", normal_style))
        
        # Build PDF
        doc.build(story)
        
        # Update invoice with PDF path
        return pdf_path
    
    async def send_invoice_email(self, invoice: Invoice, user: User, db: Session) -> bool:
        """Send invoice via email"""
        if not all([settings.smtp_username, settings.smtp_password]):
            raise HTTPException(
                status_code=500, 
                detail="Email konfiguracija nije postavljena"
            )
        
        # Generate PDF if not exists
        if not invoice.pdf_path or not os.path.exists(invoice.pdf_path):
            pdf_path = self.generate_pdf_invoice(invoice, user)
            invoice.pdf_path = pdf_path
            db.commit()
        else:
            pdf_path = invoice.pdf_path
        
        # Create email
        msg = MIMEMultipart()
        msg['From'] = settings.smtp_username
        msg['To'] = invoice.client_email
        msg['Subject'] = f"Faktura {invoice.invoice_number} - {user.full_name}"
        
        # Email body
        body = f"""
        Poštovani/a {invoice.client_name},
        
        U prilogu se nalazi faktura {invoice.invoice_number} za iznos od {invoice.amount:.2f} {invoice.currency}.
        
        Opis usluge: {invoice.description}
        
        Hvala Vam na poverenju.
        
        Srdačan pozdrav,
        {user.full_name}
        """
        
        msg.attach(MIMEText(body, 'plain'))
        
        # Attach PDF
        with open(pdf_path, "rb") as attachment:
            part = MIMEBase('application', 'octet-stream')
            part.set_payload(attachment.read())
        
        encoders.encode_base64(part)
        part.add_header(
            'Content-Disposition',
            f'attachment; filename= {os.path.basename(pdf_path)}'
        )
        msg.attach(part)
        
        # Send email
        try:
            server = smtplib.SMTP(settings.smtp_server, settings.smtp_port)
            server.starttls()
            server.login(settings.smtp_username, settings.smtp_password)
            text = msg.as_string()
            server.sendmail(settings.smtp_username, invoice.client_email, text)
            server.quit()
            
            # Update invoice status
            invoice.status = "sent"
            invoice.sent_at = datetime.utcnow()
            db.commit()
            
            return True
        except Exception as e:
            raise HTTPException(
                status_code=500, 
                detail=f"Greška pri slanju email-a: {str(e)}"
            )

invoice_service = InvoiceService()


