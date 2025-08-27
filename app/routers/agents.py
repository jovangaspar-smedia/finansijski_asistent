from typing import Dict, Any
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.auth import get_current_active_user
from app.models import User
from app.schemas import AgentRequest, AgentResponse
from app.services.agent_service import agent_service

router = APIRouter(prefix="/agents", tags=["agents"])

@router.post("/invoke", response_model=AgentResponse)
async def invoke_agent(
    agent_request: AgentRequest,
    current_user: User = Depends(get_current_active_user)
):
    """Invoke a specific agent"""
    try:
        result = await agent_service.invoke_agent(
            agent_type=agent_request.agent_type,
            task=agent_request.task,
            parameters=agent_request.parameters
        )
        
        if result.get("success", False):
            return AgentResponse(
                result=result["result"],
                agent_type=result["agent_type"],
                task=result["task"],
                metadata=result.get("metadata")
            )
        else:
            raise HTTPException(status_code=400, detail=result.get("error", "Greška pri pozivanju agenta"))
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Greška pri pozivanju agenta: {str(e)}")

@router.get("/available")
def get_available_agents(current_user: User = Depends(get_current_active_user)):
    """Get list of available agents"""
    return agent_service.get_available_agents()

@router.post("/financial-advisor")
async def financial_advisor(
    task: str,
    context: str = "",
    income: float = 0,
    expenses: float = 0,
    goals: str = "",
    current_user: User = Depends(get_current_active_user)
):
    """Invoke financial advisor agent"""
    parameters = {
        "context": context,
        "income": income,
        "expenses": expenses,
        "goals": goals
    }
    
    result = await agent_service.invoke_agent("financial_advisor", task, parameters)
    
    if result.get("success", False):
        return {"advice": result["result"]}
    else:
        raise HTTPException(status_code=400, detail=result.get("error", "Greška pri pozivanju finansijskog savetnika"))

@router.post("/document-analyzer")
async def document_analyzer(
    content: str,
    analysis_type: str = "general",
    current_user: User = Depends(get_current_active_user)
):
    """Invoke document analyzer agent"""
    parameters = {
        "content": content,
        "analysis_type": analysis_type
    }
    
    result = await agent_service.invoke_agent("document_analyzer", "Analiziraj dokument", parameters)
    
    if result.get("success", False):
        return {"analysis": result["result"]}
    else:
        raise HTTPException(status_code=400, detail=result.get("error", "Greška pri analizi dokumenta"))

@router.post("/budget-planner")
async def budget_planner(
    task: str,
    income: float = 0,
    expenses: Dict[str, float] = {},
    savings_goal: float = 0,
    current_user: User = Depends(get_current_active_user)
):
    """Invoke budget planner agent"""
    parameters = {
        "income": income,
        "expenses": expenses,
        "savings_goal": savings_goal
    }
    
    result = await agent_service.invoke_agent("budget_planner", task, parameters)
    
    if result.get("success", False):
        return {"budget_plan": result["result"]}
    else:
        raise HTTPException(status_code=400, detail=result.get("error", "Greška pri planiranju budžeta"))

@router.post("/investment-advisor")
async def investment_advisor(
    task: str,
    risk_tolerance: str = "moderate",
    investment_amount: float = 0,
    time_horizon: str = "5-10 godina",
    goals: str = "",
    current_user: User = Depends(get_current_active_user)
):
    """Invoke investment advisor agent"""
    parameters = {
        "risk_tolerance": risk_tolerance,
        "investment_amount": investment_amount,
        "time_horizon": time_horizon,
        "goals": goals
    }
    
    result = await agent_service.invoke_agent("investment_advisor", task, parameters)
    
    if result.get("success", False):
        return {"investment_advice": result["result"]}
    else:
        raise HTTPException(status_code=400, detail=result.get("error", "Greška pri investicionom savetovanju"))

@router.post("/tax-consultant")
async def tax_consultant(
    task: str,
    income_sources: list = [],
    deductions: list = [],
    business_type: str = "",
    current_user: User = Depends(get_current_active_user)
):
    """Invoke tax consultant agent"""
    parameters = {
        "income_sources": income_sources,
        "deductions": deductions,
        "business_type": business_type
    }
    
    result = await agent_service.invoke_agent("tax_consultant", task, parameters)
    
    if result.get("success", False):
        return {"tax_advice": result["result"]}
    else:
        raise HTTPException(status_code=400, detail=result.get("error", "Greška pri poreskom savetovanju"))

@router.post("/risk-assessor")
async def risk_assessor(
    task: str,
    financial_situation: Dict[str, Any] = {},
    insurance_coverage: Dict[str, Any] = {},
    family_situation: str = "",
    current_user: User = Depends(get_current_active_user)
):
    """Invoke risk assessor agent"""
    parameters = {
        "financial_situation": financial_situation,
        "insurance_coverage": insurance_coverage,
        "family_situation": family_situation
    }
    
    result = await agent_service.invoke_agent("risk_assessor", task, parameters)
    
    if result.get("success", False):
        return {"risk_assessment": result["result"]}
    else:
        raise HTTPException(status_code=400, detail=result.get("error", "Greška pri proceni rizika"))


