from typing import Dict, Any, Optional
from app.services.llm_service import llm_service
import json

class AgentService:
    def __init__(self):
        self.agents = {
            "financial_advisor": self._financial_advisor_agent,
            "document_analyzer": self._document_analyzer_agent,
            "budget_planner": self._budget_planner_agent,
            "investment_advisor": self._investment_advisor_agent,
            "tax_consultant": self._tax_consultant_agent,
            "risk_assessor": self._risk_assessor_agent
        }
    
    async def invoke_agent(self, agent_type: str, task: str, parameters: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Invoke a specific agent with given task and parameters"""
        if agent_type not in self.agents:
            return {
                "error": f"Agent tip '{agent_type}' nije podržan",
                "available_agents": list(self.agents.keys())
            }
        
        try:
            result = await self.agents[agent_type](task, parameters or {})
            return {
                "result": result,
                "agent_type": agent_type,
                "task": task,
                "success": True
            }
        except Exception as e:
            return {
                "error": f"Greška pri pozivanju agenta: {str(e)}",
                "agent_type": agent_type,
                "task": task,
                "success": False
            }
    
    async def _financial_advisor_agent(self, task: str, parameters: Dict[str, Any]) -> str:
        """Financial advisor agent"""
        context = parameters.get("context", "")
        income = parameters.get("income", 0)
        expenses = parameters.get("expenses", 0)
        goals = parameters.get("goals", "")
        
        prompt = f"""
        Finansijski savetnik - Zadatak: {task}
        
        Kontekst korisnika:
        - Prihodi: {income}
        - Rashodi: {expenses}
        - Ciljevi: {goals}
        - Dodatni kontekst: {context}
        
        Daj detaljan finansijski savet i plan akcije.
        """
        
        return await llm_service.chat_completion(prompt)
    
    async def _document_analyzer_agent(self, task: str, parameters: Dict[str, Any]) -> str:
        """Document analyzer agent"""
        document_content = parameters.get("content", "")
        analysis_type = parameters.get("analysis_type", "general")
        
        if not document_content:
            return "Nema sadržaja dokumenta za analizu."
        
        return await llm_service.analyze_document(document_content, analysis_type)
    
    async def _budget_planner_agent(self, task: str, parameters: Dict[str, Any]) -> str:
        """Budget planning agent"""
        income = parameters.get("income", 0)
        expenses = parameters.get("expenses", {})
        savings_goal = parameters.get("savings_goal", 0)
        
        prompt = f"""
        Planer budžeta - Zadatak: {task}
        
        Prihodi: {income}
        Rashodi: {json.dumps(expenses, indent=2)}
        Cilj štednje: {savings_goal}
        
        Kreiraj detaljan plan budžeta sa kategorijama rashoda, prioritetima i preporukama za štednju.
        """
        
        return await llm_service.chat_completion(prompt)
    
    async def _investment_advisor_agent(self, task: str, parameters: Dict[str, Any]) -> str:
        """Investment advisor agent"""
        risk_tolerance = parameters.get("risk_tolerance", "moderate")
        investment_amount = parameters.get("investment_amount", 0)
        time_horizon = parameters.get("time_horizon", "5-10 godina")
        goals = parameters.get("goals", "")
        
        prompt = f"""
        Investicioni savetnik - Zadatak: {task}
        
        Profil investitora:
        - Tolerancija rizika: {risk_tolerance}
        - Iznos za investiranje: {investment_amount}
        - Vremenski horizont: {time_horizon}
        - Ciljevi: {goals}
        
        Daj preporuke za investicioni portfolio i strategiju.
        """
        
        return await llm_service.chat_completion(prompt)
    
    async def _tax_consultant_agent(self, task: str, parameters: Dict[str, Any]) -> str:
        """Tax consultant agent"""
        income_sources = parameters.get("income_sources", [])
        deductions = parameters.get("deductions", [])
        business_type = parameters.get("business_type", "")
        
        prompt = f"""
        Poreski savetnik - Zadatak: {task}
        
        Izvori prihoda: {json.dumps(income_sources, indent=2)}
        Odbici: {json.dumps(deductions, indent=2)}
        Tip poslovanja: {business_type}
        
        Daj savete o optimizaciji poreskih obaveza i mogućim odbicima.
        """
        
        return await llm_service.chat_completion(prompt)
    
    async def _risk_assessor_agent(self, task: str, parameters: Dict[str, Any]) -> str:
        """Risk assessment agent"""
        financial_situation = parameters.get("financial_situation", {})
        insurance_coverage = parameters.get("insurance_coverage", {})
        family_situation = parameters.get("family_situation", "")
        
        prompt = f"""
        Procenitelj rizika - Zadatak: {task}
        
        Finansijska situacija: {json.dumps(financial_situation, indent=2)}
        Osiguranje: {json.dumps(insurance_coverage, indent=2)}
        Porodična situacija: {family_situation}
        
        Proceni finansijske rizike i daj preporuke za zaštitu.
        """
        
        return await llm_service.chat_completion(prompt)
    
    def get_available_agents(self) -> Dict[str, str]:
        """Get list of available agents with descriptions"""
        return {
            "financial_advisor": "Finansijski savetnik - opšti finansijski saveti",
            "document_analyzer": "Analitičar dokumenata - analiza finansijskih dokumenata",
            "budget_planner": "Planer budžeta - kreiranje i upravljanje budžetom",
            "investment_advisor": "Investicioni savetnik - preporuke za investiranje",
            "tax_consultant": "Poreski savetnik - optimizacija poreskih obaveza",
            "risk_assessor": "Procenitelj rizika - procena finansijskih rizika"
        }

agent_service = AgentService()
