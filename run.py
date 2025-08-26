import uvicorn
import os
from app.main import app
from app.config import settings

if __name__ == "__main__":
    # Učitaj environment varijable
    from dotenv import load_dotenv
    load_dotenv("config.env")
    
    # Konfiguracija servera iz environment varijabli
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8000"))
    
    print(f"🚀 Pokretanje Finansijski Savetnik API na {host}:{port}")
    print(f"📊 Database: {settings.database_url}")
    print(f"🤖 LLM Service: {'✅ Available' if (settings.openai_api_key or settings.openrouter_api_key) else '❌ Not configured'}")
    print(f"📧 SMTP Service: {'✅ Available' if (settings.smtp_username and settings.smtp_password) else '❌ Not configured'}")
    
    uvicorn.run(
        "app.main:app",
        host=host,
        port=port,
        reload=True,
        log_level="info"
    )
