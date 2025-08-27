from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.auth import get_current_active_user
from app.models import User, Conversation, Message
from app.schemas import ChatRequest, ChatResponse, Conversation as ConversationSchema, Message as MessageSchema
from app.services.llm_service import llm_service

router = APIRouter(prefix="/llm", tags=["llm"])

@router.post("/chat", response_model=ChatResponse)
async def chat_with_llm(
    chat_request: ChatRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Chat with LLM"""
    # Get or create conversation
    if chat_request.conversation_id:
        conversation = db.query(Conversation).filter(
            Conversation.id == chat_request.conversation_id,
            Conversation.user_id == current_user.id
        ).first()
        if not conversation:
            raise HTTPException(status_code=404, detail="Konverzacija nije pronađena")
    else:
        # Create new conversation
        conversation = Conversation(
            title=chat_request.message[:50] + "..." if len(chat_request.message) > 50 else chat_request.message,
            user_id=current_user.id
        )
        db.add(conversation)
        db.commit()
        db.refresh(conversation)
    
    # Save user message
    user_message = Message(
        content=chat_request.message,
        role="user",
        conversation_id=conversation.id
    )
    db.add(user_message)
    db.commit()
    
    # Get conversation context
    context = None
    if chat_request.context:
        context = chat_request.context
    else:
        # Get previous messages for context
        previous_messages = db.query(Message).filter(
            Message.conversation_id == conversation.id
        ).order_by(Message.created_at.desc()).limit(5).all()
        
        if previous_messages:
            context = "\n".join([f"{msg.role}: {msg.content}" for msg in reversed(previous_messages)])
    
    # Get LLM response
    llm_response = await llm_service.chat_completion(
        message=chat_request.message,
        context=context
    )
    
    # Save assistant message
    assistant_message = Message(
        content=llm_response,
        role="assistant",
        conversation_id=conversation.id
    )
    db.add(assistant_message)
    db.commit()
    db.refresh(assistant_message)
    
    return ChatResponse(
        response=llm_response,
        conversation_id=conversation.id,
        message_id=assistant_message.id
    )

@router.get("/conversations", response_model=List[ConversationSchema])
def get_conversations(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get user conversations"""
    conversations = db.query(Conversation).filter(
        Conversation.user_id == current_user.id
    ).order_by(Conversation.updated_at.desc()).all()
    
    return conversations

@router.get("/conversations/{conversation_id}/messages", response_model=List[MessageSchema])
def get_conversation_messages(
    conversation_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get messages from specific conversation"""
    # Verify conversation belongs to user
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id
    ).first()
    
    if not conversation:
        raise HTTPException(status_code=404, detail="Konverzacija nije pronađena")
    
    messages = db.query(Message).filter(
        Message.conversation_id == conversation_id
    ).order_by(Message.created_at.asc()).all()
    
    return messages

@router.post("/analyze-document")
async def analyze_document(
    document_content: str,
    analysis_type: str = "general",
    current_user: User = Depends(get_current_active_user)
):
    """Analyze document using LLM"""
    try:
        analysis = await llm_service.analyze_document(document_content, analysis_type)
        return {"analysis": analysis, "analysis_type": analysis_type}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Greška pri analizi dokumenta: {str(e)}")

@router.post("/financial-advice")
async def get_financial_advice(
    user_context: str,
    current_user: User = Depends(get_current_active_user)
):
    """Get personalized financial advice"""
    try:
        advice = await llm_service.generate_financial_advice(user_context)
        return {"advice": advice}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Greška pri generisanju saveta: {str(e)}")

@router.post("/summarize-conversation")
async def summarize_conversation(
    conversation_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Summarize conversation"""
    # Get conversation messages
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id
    ).first()
    
    if not conversation:
        raise HTTPException(status_code=404, detail="Konverzacija nije pronađena")
    
    messages = db.query(Message).filter(
        Message.conversation_id == conversation_id
    ).order_by(Message.created_at.asc()).all()
    
    if not messages:
        raise HTTPException(status_code=400, detail="Konverzacija nema poruka")
    
    # Convert to list format for LLM service
    conversation_messages = [
        {"role": msg.role, "content": msg.content} for msg in messages
    ]
    
    try:
        summary = await llm_service.summarize_conversation(conversation_messages)
        return {"summary": summary}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Greška pri sažimanju konverzacije: {str(e)}")


