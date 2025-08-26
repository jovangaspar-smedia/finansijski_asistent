import openai
from typing import Optional, Dict, Any
from app.config import settings


class LLMService:
    def __init__(self):
        if settings.openrouter_api_key:
            openai.api_key = settings.openrouter_api_key
            openai.api_base = "https://openrouter.ai/api/v1"
            self.chat_model = "deepseek/deepseek-r1:free"
        elif settings.openai_api_key:
            openai.api_key = settings.openai_api_key
            self.chat_model = "gpt-3.5-turbo"
        else:
            self.chat_model = None
    
    async def chat_completion(
        self, 
        message: str, 
        context: Optional[str] = None,
        system_prompt: Optional[str] = None
    ) -> str:
        """Chat completion with optional context and system prompt"""
        if not self.chat_model:
            return "LLM servis nije konfigurisan. Molimo dodajte OpenAI API ključ."
        
        messages = []
        
        # Add system message
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        else:
            messages.append({"role": "system", "content": "Ti si finansijski savetnik koji pomaže korisnicima sa finansijskim pitanjima."})
        
        # Add context if provided
        if context:
            messages.append({"role": "system", "content": f"Kontekst: {context}"})
        
        # Add user message
        messages.append({"role": "user", "content": message})
        
        try:
            response = openai.ChatCompletion.create(
                model=self.chat_model,
                messages=messages,
                temperature=0.7
            )
            return response.choices[0].message.content
        except Exception as e:
            return f"Greška u komunikaciji sa LLM: {str(e)}"
    
    async def analyze_document(self, document_content: str, analysis_type: str = "general") -> str:
        """Analyze document content using LLM"""
        system_prompts = {
            "financial": "Analiziraj finansijski dokument i izvuci ključne informacije o prihodima, rashodima, profitabilnosti i finansijskom zdravlju.",
            "legal": "Analiziraj pravni dokument i izvuci ključne obaveze, rokove i pravne implikacije.",
            "general": "Analiziraj dokument i izvuci ključne informacije i sažetak."
        }
        
        system_prompt = system_prompts.get(analysis_type, system_prompts["general"])
        
        return await self.chat_completion(
            f"Analiziraj sledeći dokument:\n\n{document_content}",
            system_prompt=system_prompt
        )
    
    async def generate_financial_advice(self, user_context: str) -> str:
        """Generate personalized financial advice"""
        system_prompt = """
        Ti si ekspert finansijski savetnik. Na osnovu informacija o korisniku, 
        daj konkretne i praktične savete za upravljanje finansijama, 
        investiranje, štednju i planiranje budžeta.
        """
        
        return await self.chat_completion(
            f"Kontekst korisnika: {user_context}\n\nDaj mi finansijski savet:",
            system_prompt=system_prompt
        )
    
    async def summarize_conversation(self, conversation_messages: list) -> str:
        """Summarize conversation history"""
        system_prompt = "Sažmi konverzaciju i izvuci ključne tačke i zaključke."
        
        conversation_text = "\n".join([
            f"{msg['role']}: {msg['content']}" 
            for msg in conversation_messages
        ])
        
        return await self.chat_completion(
            f"Sažmi sledeću konverzaciju:\n\n{conversation_text}",
            system_prompt=system_prompt
        )

llm_service = LLMService()
