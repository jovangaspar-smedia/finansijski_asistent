from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from app.database import get_db
from app.models import User
from app.schemas import Document, DocumentCreate, DocumentUpdate
from app.services.document_service import document_service
from app.auth import get_current_user

router = APIRouter(prefix="/documents", tags=["documents"])

@router.post("/upload", response_model=Document)
async def upload_document(
    file: UploadFile = File(...),
    title: Optional[str] = Form(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Upload a new document
    
    Supported file types: PDF, DOC, DOCX, TXT, CSV, XLSX, XLS
    """
    try:
        document = await document_service.upload_document(
            file=file,
            user=current_user,
            db=db,
            title=title
        )
        return document
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Greška pri upload-u dokumenta: {str(e)}")

@router.get("/", response_model=List[Document])
async def get_documents(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get all documents for the current user with pagination
    """
    documents = document_service.get_user_documents(
        user=current_user,
        db=db,
        skip=skip,
        limit=limit
    )
    return documents

@router.get("/{document_id}", response_model=Document)
async def get_document(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get a specific document by ID
    """
    document = document_service.get_document(document_id, current_user, db)
    if not document:
        raise HTTPException(status_code=404, detail="Dokument nije pronađen")
    return document

@router.put("/{document_id}", response_model=Document)
async def update_document(
    document_id: int,
    document_update: DocumentUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Update document title and content
    """
    document = document_service.update_document(
        document_id=document_id,
        document_update=document_update,
        user=current_user,
        db=db
    )
    if not document:
        raise HTTPException(status_code=404, detail="Dokument nije pronađen")
    return document

@router.delete("/{document_id}")
async def delete_document(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Delete a document
    """
    success = document_service.delete_document(document_id, current_user, db)
    if not success:
        raise HTTPException(status_code=404, detail="Dokument nije pronađen")
    return {"message": "Dokument je uspešno obrisan"}

@router.post("/{document_id}/analyze")
async def analyze_document(
    document_id: int,
    analysis_type: str = Form("general"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Analyze document using AI
    
    Analysis types: general, summary, keywords, sentiment, structure
    """
    try:
        analysis = await document_service.analyze_document(
            document_id=document_id,
            user=current_user,
            db=db,
            analysis_type=analysis_type
        )
        return {"analysis": analysis}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Greška pri analizi dokumenta: {str(e)}")

@router.post("/{document_id}/summary")
async def get_document_summary(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get document summary using AI
    """
    try:
        summary = await document_service.get_document_summary(
            document_id=document_id,
            user=current_user,
            db=db
        )
        return {"summary": summary}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Greška pri generisanju sažetka: {str(e)}")

@router.post("/{document_id}/keywords")
async def extract_keywords(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Extract keywords from document using AI
    """
    try:
        keywords = await document_service.extract_keywords(
            document_id=document_id,
            user=current_user,
            db=db
        )
        return {"keywords": keywords}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Greška pri izvlačenju ključnih reči: {str(e)}")

@router.get("/search/{query}")
async def search_documents(
    query: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Search documents by title or content
    """
    documents = document_service.search_documents(
        user=current_user,
        db=db,
        query=query
    )
    return documents

@router.get("/type/{file_type}")
async def get_documents_by_type(
    file_type: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get documents filtered by file type
    """
    documents = document_service.get_documents_by_type(
        user=current_user,
        db=db,
        file_type=file_type
    )
    return documents

@router.get("/stats/summary")
async def get_documents_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get document statistics for the current user
    """
    stats = document_service.get_documents_stats(
        user=current_user,
        db=db
    )
    return stats

@router.get("/download/{document_id}")
async def download_document(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Download document file
    """
    document = document_service.get_document(document_id, current_user, db)
    if not document:
        raise HTTPException(status_code=404, detail="Dokument nije pronađen")
    
    if not document.file_path:
        raise HTTPException(status_code=404, detail="Fajl nije pronađen")
    
    import os
    if not os.path.exists(document.file_path):
        raise HTTPException(status_code=404, detail="Fajl ne postoji na serveru")
    
    from fastapi.responses import FileResponse
    return FileResponse(
        path=document.file_path,
        filename=document.title,
        media_type='application/octet-stream'
    )

@router.get("/content/{document_id}")
async def get_document_content(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get document text content
    """
    document = document_service.get_document(document_id, current_user, db)
    if not document:
        raise HTTPException(status_code=404, detail="Dokument nije pronađen")
    
    return {
        "id": document.id,
        "title": document.title,
        "content": document.content,
        "file_type": document.file_type,
        "file_size": document.file_size
    }
