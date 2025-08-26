from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os

from app.database import engine
from app.models import Base
from app.routers import auth, llm, agents, documents, invoices, charts
from app.config import settings

# Create database tables
Base.metadata.create_all(bind=engine)

# Create FastAPI app
app = FastAPI(
    title="Finansijski Savetnik API",
    description="API za finansijski savetnik sa LLM integracijom, agentima, dokumentima, fakturama i graficima",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure this properly for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create upload directories
os.makedirs(settings.upload_dir, exist_ok=True)
os.makedirs(settings.temp_dir, exist_ok=True)

# Mount static files
app.mount("/uploads", StaticFiles(directory=settings.upload_dir), name="uploads")

# Include routers
app.include_router(auth.router, prefix="/api/v1")
app.include_router(llm.router, prefix="/api/v1")
app.include_router(agents.router, prefix="/api/v1")
app.include_router(documents.router, prefix="/api/v1")
app.include_router(invoices.router, prefix="/api/v1")
app.include_router(charts.router, prefix="/api/v1")

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Dobrodošli u Finansijski Savetnik API",
        "version": "1.0.0",
        "docs": "/docs",
        "redoc": "/redoc"
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "database": "connected",
        "llm_service": "available" if (settings.openai_api_key or settings.openrouter_api_key) else "not_configured",
        "smtp_service": "available" if (settings.smtp_username and settings.smtp_password) else "not_configured",
        "environment": {
            "database_url": settings.database_url.split("://")[0] if settings.database_url else "not_configured",
            "upload_dir": settings.upload_dir,
            "temp_dir": settings.temp_dir
        }
    }

@app.get("/api/v1")
async def api_info():
    """API information"""
    return {
        "name": "Finansijski Savetnik API",
        "version": "1.0.0",
        "endpoints": {
            "authentication": "/api/v1/auth",
            "llm": "/api/v1/llm",
            "agents": "/api/v1/agents",
            "documents": "/api/v1/documents",
            "invoices": "/api/v1/invoices",
            "charts": "/api/v1/charts"
        },
        "features": [
            "Prijava i registracija korisnika",
            "Komunikacija sa LLM",
            "Pozivanje agenata (finansijski savetnik, analitičar dokumenata, itd.)",
            "Upravljanje dokumentima",
            "Kreiranje i slanje PDF faktura",
            "Generisanje grafikona i dashboard-a"
        ]
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
