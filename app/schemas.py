from pydantic import BaseModel, EmailStr
from typing import Optional, List, Dict, Any
from datetime import datetime

# User schemas
class UserBase(BaseModel):
    email: EmailStr
    username: str
    full_name: str

class UserCreate(UserBase):
    password: str

class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    username: Optional[str] = None
    full_name: Optional[str] = None
    password: Optional[str] = None

class User(UserBase):
    id: int
    is_active: bool
    is_superuser: bool
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        orm_mode = True

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    email: Optional[str] = None

# Document schemas
class DocumentBase(BaseModel):
    title: str
    content: Optional[str] = None

class DocumentCreate(DocumentBase):
    pass

class DocumentUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None

class Document(DocumentBase):
    id: int
    file_path: Optional[str] = None
    file_type: Optional[str] = None
    file_size: Optional[int] = None
    user_id: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        orm_mode = True

# Conversation schemas
class ConversationBase(BaseModel):
    title: str

class ConversationCreate(ConversationBase):
    pass

class ConversationUpdate(BaseModel):
    title: Optional[str] = None

class Conversation(ConversationBase):
    id: int
    user_id: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        orm_mode = True

# Message schemas
class MessageBase(BaseModel):
    content: str
    role: str

class MessageCreate(MessageBase):
    conversation_id: int

class Message(MessageBase):
    id: int
    conversation_id: int
    created_at: datetime
    
    class Config:
        orm_mode = True

# Invoice schemas
class InvoiceBase(BaseModel):
    client_name: str
    client_email: EmailStr
    amount: float
    currency: str = "RSD"
    description: str

class InvoiceCreate(InvoiceBase):
    pass

class InvoiceUpdate(BaseModel):
    client_name: Optional[str] = None
    client_email: Optional[EmailStr] = None
    amount: Optional[float] = None
    currency: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None

class Invoice(InvoiceBase):
    id: int
    invoice_number: str
    status: str
    user_id: int
    pdf_path: Optional[str] = None
    created_at: datetime
    sent_at: Optional[datetime] = None
    
    class Config:
        orm_mode = True

# Chart schemas
class ChartBase(BaseModel):
    title: str
    chart_type: str
    data: Dict[str, Any]
    config: Optional[Dict[str, Any]] = None

class ChartCreate(ChartBase):
    pass

class ChartUpdate(BaseModel):
    title: Optional[str] = None
    chart_type: Optional[str] = None
    data: Optional[Dict[str, Any]] = None
    config: Optional[Dict[str, Any]] = None

class Chart(ChartBase):
    id: int
    user_id: int
    created_at: datetime
    
    class Config:
        orm_mode = True

# LLM schemas
class ChatRequest(BaseModel):
    message: str
    conversation_id: Optional[int] = None
    context: Optional[str] = None

class ChatResponse(BaseModel):
    response: str
    conversation_id: int
    message_id: int

# Agent schemas
class AgentRequest(BaseModel):
    agent_type: str  # financial_advisor, document_analyzer, etc.
    task: str
    parameters: Optional[Dict[str, Any]] = None

class AgentResponse(BaseModel):
    result: str
    agent_type: str
    task: str
    metadata: Optional[Dict[str, Any]] = None
