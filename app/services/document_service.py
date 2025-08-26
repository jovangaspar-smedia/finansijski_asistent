import os
import aiofiles
import pandas as pd
from typing import List, Optional
from fastapi import UploadFile, HTTPException
from sqlalchemy.orm import Session
from app.models import Document, User
from app.schemas import DocumentCreate, DocumentUpdate
from app.config import settings
from app.services.llm_service import llm_service

# Import biblioteke za različite tipove fajlova
try:
    import PyPDF2
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False

try:
    from docx import Document as DocxDocument
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False

class DocumentService:
    def __init__(self):
        # Create upload directories if they don't exist
        os.makedirs(settings.upload_dir, exist_ok=True)
        os.makedirs(settings.temp_dir, exist_ok=True)
    
    async def upload_document(
        self, 
        file: UploadFile, 
        user: User, 
        db: Session,
        title: Optional[str] = None
    ) -> Document:
        """Upload and save document"""
        # Validate file type
        allowed_types = ['.pdf', '.doc', '.docx', '.txt', '.csv', '.xlsx', '.xls']
        file_ext = os.path.splitext(file.filename)[1].lower()
        
        if file_ext not in allowed_types:
            raise HTTPException(
                status_code=400, 
                detail=f"Tip fajla {file_ext} nije podržan. Podržani tipovi: {', '.join(allowed_types)}"
            )
        
        # Generate file path
        filename = f"{user.id}_{file.filename}"
        file_path = os.path.join(settings.upload_dir, filename)
        
        # Save file
        try:
            async with aiofiles.open(file_path, 'wb') as f:
                content = await file.read()
                await f.write(content)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Greška pri čuvanju fajla: {str(e)}")
        
        # Extract text content if possible
        content = await self._extract_text_content(file_path, file_ext)
        
        # Create document record
        document_data = DocumentCreate(
            title=title or file.filename,
            content=content,
            file_path=file_path,
            file_type=file_ext,
            file_size=len(content) if content else 0
        )
        
        db_document = Document(
            **document_data.dict(),
            user_id=user.id
        )
        
        db.add(db_document)
        db.commit()
        db.refresh(db_document)
        
        return db_document
    
    async def _extract_text_content(self, file_path: str, file_ext: str) -> Optional[str]:
        """Extract text content from document"""
        try:
            if file_ext == '.txt':
                # Čitanje TXT fajlova
                async with aiofiles.open(file_path, 'r', encoding='utf-8') as f:
                    return await f.read()
            
            elif file_ext == '.pdf':
                # Čitanje PDF fajlova
                if not PDF_AVAILABLE:
                    return "PDF čitanje nije dostupno. Instalirajte PyPDF2: pip install PyPDF2"
                
                try:
                    with open(file_path, 'rb') as file:
                        pdf_reader = PyPDF2.PdfReader(file)
                        text = ""
                        for page in pdf_reader.pages:
                            text += page.extract_text() + "\n"
                        return text.strip()
                except Exception as e:
                    return f"Greška pri čitanju PDF-a: {str(e)}"
            
            elif file_ext == '.docx':
                # Čitanje DOCX fajlova
                if not DOCX_AVAILABLE:
                    return "DOCX čitanje nije dostupno. Instalirajte python-docx: pip install python-docx"
                
                try:
                    doc = DocxDocument(file_path)
                    text = ""
                    for paragraph in doc.paragraphs:
                        text += paragraph.text + "\n"
                    return text.strip()
                except Exception as e:
                    return f"Greška pri čitanju DOCX-a: {str(e)}"
            
            elif file_ext == '.doc':
                # Za .doc fajlove (stari format) - možemo samo vratiti informaciju
                return "DOC fajlovi (stari Word format) nisu podržani. Konvertujte u DOCX format."
            
            elif file_ext == '.csv':
                # Čitanje CSV fajlova
                try:
                    df = pd.read_csv(file_path, encoding='utf-8')
                    return f"CSV podaci:\n{df.to_string()}"
                except Exception as e:
                    try:
                        # Pokušaj sa drugim encoding-om
                        df = pd.read_csv(file_path, encoding='latin-1')
                        return f"CSV podaci:\n{df.to_string()}"
                    except Exception as e2:
                        return f"Greška pri čitanju CSV-a: {str(e2)}"
            
            elif file_ext in ['.xlsx', '.xls']:
                # Čitanje Excel fajlova
                try:
                    # Čitaj sve sheet-ove
                    excel_file = pd.ExcelFile(file_path)
                    text = f"Excel fajl sa {len(excel_file.sheet_names)} sheet-ova:\n\n"
                    
                    for sheet_name in excel_file.sheet_names:
                        df = pd.read_excel(file_path, sheet_name=sheet_name)
                        text += f"Sheet: {sheet_name}\n"
                        text += f"{df.to_string()}\n\n"
                    
                    return text.strip()
                except Exception as e:
                    return f"Greška pri čitanju Excel fajla: {str(e)}"
            
            else:
                return f"Tip fajla {file_ext} nije podržan za ekstrakciju teksta."
                
        except Exception as e:
            return f"Greška pri ekstrakciji teksta: {str(e)}"
    
    def get_user_documents(self, user: User, db: Session, skip: int = 0, limit: int = 100) -> List[Document]:
        """Get all documents for a user"""
        return db.query(Document).filter(Document.user_id == user.id).offset(skip).limit(limit).all()
    
    def get_document(self, document_id: int, user: User, db: Session) -> Optional[Document]:
        """Get specific document by ID"""
        return db.query(Document).filter(
            Document.id == document_id,
            Document.user_id == user.id
        ).first()
    
    def update_document(
        self, 
        document_id: int, 
        document_update: DocumentUpdate, 
        user: User, 
        db: Session
    ) -> Optional[Document]:
        """Update document"""
        document = self.get_document(document_id, user, db)
        if not document:
            return None
        
        update_data = document_update.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(document, field, value)
        
        db.commit()
        db.refresh(document)
        return document
    
    def delete_document(self, document_id: int, user: User, db: Session) -> bool:
        """Delete document"""
        document = self.get_document(document_id, user, db)
        if not document:
            return False
        
        # Delete file from filesystem
        if document.file_path and os.path.exists(document.file_path):
            try:
                os.remove(document.file_path)
            except Exception:
                pass  # Continue even if file deletion fails
        
        db.delete(document)
        db.commit()
        return True
    
    async def analyze_document(self, document_id: int, user: User, db: Session, analysis_type: str = "general") -> str:
        """Analyze document using LLM"""
        document = self.get_document(document_id, user, db)
        if not document:
            raise HTTPException(status_code=404, detail="Dokument nije pronađen")
        
        if not document.content:
            # Try to extract content from file
            if document.file_path and os.path.exists(document.file_path):
                document.content = await self._extract_text_content(document.file_path, document.file_type)
        
        if not document.content:
            raise HTTPException(status_code=400, detail="Nije moguće izvući sadržaj dokumenta za analizu")
        
        return await llm_service.analyze_document(document.content, analysis_type)
    
    def search_documents(self, user: User, db: Session, query: str) -> List[Document]:
        """Search documents by title or content"""
        return db.query(Document).filter(
            Document.user_id == user.id,
            (Document.title.contains(query) | Document.content.contains(query))
        ).all()
    
    async def get_document_summary(self, document_id: int, user: User, db: Session) -> str:
        """Get document summary using LLM"""
        document = self.get_document(document_id, user, db)
        if not document:
            raise HTTPException(status_code=404, detail="Dokument nije pronađen")
        
        if not document.content:
            raise HTTPException(status_code=400, detail="Dokument nema sadržaj za sažimanje")
        
        prompt = f"Sažmi sledeći dokument u 2-3 rečenice:\n\n{document.content[:2000]}"
        return await llm_service.chat_completion(prompt)
    
    async def extract_keywords(self, document_id: int, user: User, db: Session) -> str:
        """Extract keywords from document using LLM"""
        document = self.get_document(document_id, user, db)
        if not document:
            raise HTTPException(status_code=404, detail="Dokument nije pronađen")
        
        if not document.content:
            raise HTTPException(status_code=400, detail="Dokument nema sadržaj za analizu")
        
        prompt = f"Izvuci ključne reči iz sledećeg dokumenta (maksimalno 10 reči):\n\n{document.content[:2000]}"
        return await llm_service.chat_completion(prompt)
    
    def get_documents_by_type(self, user: User, db: Session, file_type: str) -> List[Document]:
        """Get documents filtered by file type"""
        return db.query(Document).filter(
            Document.user_id == user.id,
            Document.file_type == file_type
        ).all()
    
    def get_documents_stats(self, user: User, db: Session) -> dict:
        """Get document statistics for user"""
        total_docs = db.query(Document).filter(Document.user_id == user.id).count()
        
        # Count by file type
        type_counts = {}
        documents = db.query(Document).filter(Document.user_id == user.id).all()
        for doc in documents:
            type_counts[doc.file_type] = type_counts.get(doc.file_type, 0) + 1
        
        # Total size
        total_size = sum(doc.file_size for doc in documents)
        
        return {
            "total_documents": total_docs,
            "total_size_bytes": total_size,
            "total_size_mb": round(total_size / (1024 * 1024), 2),
            "by_file_type": type_counts
        }

document_service = DocumentService()

