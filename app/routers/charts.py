from typing import List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.auth import get_current_active_user
from app.models import User
from app.schemas import Chart as ChartSchema, ChartCreate, ChartUpdate
from app.services.chart_service import chart_service

router = APIRouter(prefix="/charts", tags=["charts"])

@router.post("/", response_model=ChartSchema)
def create_chart(
    chart: ChartCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Create a new chart"""
    try:
        new_chart = chart_service.create_chart(chart, current_user, db)
        return new_chart
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/", response_model=List[ChartSchema])
def get_charts(
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get all charts for current user"""
    charts = chart_service.get_user_charts(current_user, db, skip, limit)
    return charts

@router.get("/{chart_id}", response_model=ChartSchema)
def get_chart(
    chart_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get specific chart"""
    chart = chart_service.get_chart(chart_id, current_user, db)
    if not chart:
        raise HTTPException(status_code=404, detail="Grafikon nije pronađen")
    return chart

@router.put("/{chart_id}", response_model=ChartSchema)
def update_chart(
    chart_id: int,
    chart_update: ChartUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Update chart"""
    chart = chart_service.update_chart(chart_id, chart_update, current_user, db)
    if not chart:
        raise HTTPException(status_code=404, detail="Grafikon nije pronađen")
    return chart

@router.delete("/{chart_id}")
def delete_chart(
    chart_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Delete chart"""
    success = chart_service.delete_chart(chart_id, current_user, db)
    if not success:
        raise HTTPException(status_code=404, detail="Grafikon nije pronađen")
    return {"message": "Grafikon je uspešno obrisan"}

@router.post("/generate-matplotlib")
def generate_matplotlib_chart(
    chart_data: Dict[str, Any],
    chart_type: str,
    current_user: User = Depends(get_current_active_user)
):
    """Generate chart using matplotlib and return base64 image"""
    try:
        image_base64 = chart_service.generate_matplotlib_chart(chart_data, chart_type)
        return {
            "image": image_base64,
            "chart_type": chart_type,
            "format": "base64"
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/generate-plotly")
def generate_plotly_chart(
    chart_data: Dict[str, Any],
    chart_type: str,
    current_user: User = Depends(get_current_active_user)
):
    """Generate interactive chart using Plotly"""
    try:
        plotly_chart = chart_service.generate_plotly_chart(chart_data, chart_type)
        return {
            "chart": plotly_chart,
            "chart_type": chart_type,
            "format": "plotly"
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/types")
def get_available_chart_types(current_user: User = Depends(get_current_active_user)):
    """Get list of available chart types"""
    return chart_service.get_available_chart_types()

@router.post("/financial-dashboard")
def create_financial_dashboard(
    financial_data: Dict[str, Any],
    current_user: User = Depends(get_current_active_user)
):
    """Create comprehensive financial dashboard"""
    try:
        dashboard = chart_service.create_financial_dashboard(financial_data)
        return dashboard
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/quick-chart")
def create_quick_chart(
    chart_type: str,
    data: Dict[str, Any],
    title: str = "Quick Chart",
    current_user: User = Depends(get_current_active_user)
):
    """Create a quick chart without saving to database"""
    try:
        if chart_type == "matplotlib":
            image_base64 = chart_service.generate_matplotlib_chart(data, chart_type)
            return {
                "image": image_base64,
                "chart_type": chart_type,
                "title": title,
                "format": "base64"
            }
        elif chart_type == "plotly":
            plotly_chart = chart_service.generate_plotly_chart(data, chart_type)
            return {
                "chart": plotly_chart,
                "chart_type": chart_type,
                "title": title,
                "format": "plotly"
            }
        else:
            raise HTTPException(status_code=400, detail=f"Tip grafikona '{chart_type}' nije podržan")
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


