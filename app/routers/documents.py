from typing import List
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session

from app.database import get_db
from app.auth import get_current_active_user
from app.models import User
from app.schemas import Document as DocumentSchema, DocumentCreate, DocumentUpdate
from app.services.document_service import document_service

router = APIRouter(prefix="/documents", tags=["documents"])

@router.post("/upload", response_model=DocumentSchema)
async def upload_document(
    file: UploadFile = File(...),
    title: str = Form(None),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Upload a new document"""
    try:
        document = await document_service.upload_document(file, current_user, db, title)
        return document
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/", response_model=List[DocumentSchema])
def get_documents(
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get all documents for current user"""
    documents = document_service.get_user_documents(current_user, db, skip, limit)
    return documents

@router.get("/{document_id}", response_model=DocumentSchema)
def get_document(
    document_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get specific document"""
    document = document_service.get_document(document_id, current_user, db)
    if not document:
        raise HTTPException(status_code=404, detail="Dokument nije pronađen")
    return document

@router.put("/{document_id}", response_model=DocumentSchema)
def update_document(
    document_id: int,
    document_update: DocumentUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Update document"""
    document = document_service.update_document(document_id, document_update, current_user, db)
    if not document:
        raise HTTPException(status_code=404, detail="Dokument nije pronađen")
    return document

@router.delete("/{document_id}")
def delete_document(
    document_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Delete document"""
    success = document_service.delete_document(document_id, current_user, db)
    if not success:
        raise HTTPException(status_code=404, detail="Dokument nije pronađen")
    return {"message": "Dokument je uspešno obrisan"}

@router.post("/{document_id}/analyze")
async def analyze_document(
    document_id: int,
    analysis_type: str = "general",
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Analyze document using LLM"""
    try:
        analysis = await document_service.analyze_document(document_id, current_user, db, analysis_type)
        return {"analysis": analysis, "analysis_type": analysis_type}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/search/{query}")
def search_documents(
    query: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Search documents by title or content"""
    documents = document_service.search_documents(current_user, db, query)
    return documents

@router.post("/{document_id}/summary")
async def get_document_summary(
    document_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get document summary using LLM"""
    try:
        summary = await document_service.get_document_summary(document_id, current_user, db)
        return {"summary": summary}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/{document_id}/keywords")
async def extract_keywords(
    document_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Extract keywords from document using LLM"""
    try:
        keywords = await document_service.extract_keywords(document_id, current_user, db)
        return {"keywords": keywords}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/type/{file_type}")
def get_documents_by_type(
    file_type: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get documents filtered by file type"""
    documents = document_service.get_documents_by_type(current_user, db, file_type)
    return documents

@router.get("/stats/summary")
def get_documents_stats(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get document statistics for current user"""
    stats = document_service.get_documents_stats(current_user, db)
    return stats

