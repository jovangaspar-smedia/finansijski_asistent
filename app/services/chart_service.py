import os
import json
import base64
from typing import Dict, Any, List, Optional
from io import BytesIO
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import kaleido

from app.models import Chart, User
from app.schemas import ChartCreate, ChartUpdate
from app.config import settings

class ChartService:
    def __init__(self):
        os.makedirs(settings.upload_dir, exist_ok=True)
        # Set matplotlib style
        plt.style.use('seaborn')
        sns.set_palette("husl")
    
    def create_chart(self, chart_data: ChartCreate, user: User, db) -> Chart:
        """Create new chart"""
        db_chart = Chart(
            **chart_data.dict(),
            user_id=user.id
        )
        
        db.add(db_chart)
        db.commit()
        db.refresh(db_chart)
        
        return db_chart
    
    def get_user_charts(self, user: User, db, skip: int = 0, limit: int = 100) -> List[Chart]:
        """Get all charts for a user"""
        return db.query(Chart).filter(Chart.user_id == user.id).offset(skip).limit(limit).all()
    
    def get_chart(self, chart_id: int, user: User, db) -> Optional[Chart]:
        """Get specific chart by ID"""
        return db.query(Chart).filter(
            Chart.id == chart_id,
            Chart.user_id == user.id
        ).first()
    
    def update_chart(
        self, 
        chart_id: int, 
        chart_update: ChartUpdate, 
        user: User, 
        db
    ) -> Optional[Chart]:
        """Update chart"""
        chart = self.get_chart(chart_id, user, db)
        if not chart:
            return None
        
        update_data = chart_update.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(chart, field, value)
        
        db.commit()
        db.refresh(chart)
        return chart
    
    def delete_chart(self, chart_id: int, user: User, db) -> bool:
        """Delete chart"""
        chart = self.get_chart(chart_id, user, db)
        if not chart:
            return False
        
        db.delete(chart)
        db.commit()
        return True
    
    def generate_matplotlib_chart(self, chart_data: Dict[str, Any], chart_type: str) -> str:
        """Generate chart using matplotlib and return base64 encoded image"""
        plt.figure(figsize=(10, 6))
        
        try:
            if chart_type == "line":
                self._create_line_chart(chart_data)
            elif chart_type == "bar":
                self._create_bar_chart(chart_data)
            elif chart_type == "pie":
                self._create_pie_chart(chart_data)
            elif chart_type == "scatter":
                self._create_scatter_chart(chart_data)
            elif chart_type == "histogram":
                self._create_histogram_chart(chart_data)
            else:
                raise ValueError(f"Tip grafikona '{chart_type}' nije podržan")
            
            # Save to bytes
            img_buffer = BytesIO()
            plt.savefig(img_buffer, format='png', dpi=300, bbox_inches='tight')
            img_buffer.seek(0)
            plt.close()
            
            # Convert to base64
            img_base64 = base64.b64encode(img_buffer.getvalue()).decode()
            return img_base64
            
        except Exception as e:
            plt.close()
            raise Exception(f"Greška pri generisanju grafikona: {str(e)}")
    
    def generate_plotly_chart(self, chart_data: Dict[str, Any], chart_type: str) -> Dict[str, Any]:
        """Generate interactive chart using Plotly"""
        try:
            if chart_type == "line":
                fig = self._create_plotly_line_chart(chart_data)
            elif chart_type == "bar":
                fig = self._create_plotly_bar_chart(chart_data)
            elif chart_type == "pie":
                fig = self._create_plotly_pie_chart(chart_data)
            elif chart_type == "scatter":
                fig = self._create_plotly_scatter_chart(chart_data)
            elif chart_type == "histogram":
                fig = self._create_plotly_histogram_chart(chart_data)
            else:
                raise ValueError(f"Tip grafikona '{chart_type}' nije podržan")
            
            return fig.to_dict()
            
        except Exception as e:
            raise Exception(f"Greška pri generisanju Plotly grafikona: {str(e)}")
    
    def _create_line_chart(self, data: Dict[str, Any]):
        """Create line chart with matplotlib"""
        x = data.get('x', [])
        y = data.get('y', [])
        title = data.get('title', 'Line Chart')
        
        plt.plot(x, y, marker='o', linewidth=2, markersize=6)
        plt.title(title, fontsize=16, fontweight='bold')
        plt.xlabel(data.get('xlabel', 'X Axis'))
        plt.ylabel(data.get('ylabel', 'Y Axis'))
        plt.grid(True, alpha=0.3)
    
    def _create_bar_chart(self, data: Dict[str, Any]):
        """Create bar chart with matplotlib"""
        x = data.get('x', [])
        y = data.get('y', [])
        title = data.get('title', 'Bar Chart')
        
        plt.bar(x, y, color='skyblue', edgecolor='navy', alpha=0.7)
        plt.title(title, fontsize=16, fontweight='bold')
        plt.xlabel(data.get('xlabel', 'Categories'))
        plt.ylabel(data.get('ylabel', 'Values'))
        plt.xticks(rotation=45)
    
    def _create_pie_chart(self, data: Dict[str, Any]):
        """Create pie chart with matplotlib"""
        labels = data.get('labels', [])
        values = data.get('values', [])
        title = data.get('title', 'Pie Chart')
        
        plt.pie(values, labels=labels, autopct='%1.1f%%', startangle=90)
        plt.title(title, fontsize=16, fontweight='bold')
        plt.axis('equal')
    
    def _create_scatter_chart(self, data: Dict[str, Any]):
        """Create scatter chart with matplotlib"""
        x = data.get('x', [])
        y = data.get('y', [])
        title = data.get('title', 'Scatter Chart')
        
        plt.scatter(x, y, alpha=0.6, s=50)
        plt.title(title, fontsize=16, fontweight='bold')
        plt.xlabel(data.get('xlabel', 'X Axis'))
        plt.ylabel(data.get('ylabel', 'Y Axis'))
        plt.grid(True, alpha=0.3)
    
    def _create_histogram_chart(self, data: Dict[str, Any]):
        """Create histogram chart with matplotlib"""
        values = data.get('values', [])
        title = data.get('title', 'Histogram')
        
        plt.hist(values, bins=20, alpha=0.7, edgecolor='black')
        plt.title(title, fontsize=16, fontweight='bold')
        plt.xlabel(data.get('xlabel', 'Values'))
        plt.ylabel(data.get('ylabel', 'Frequency'))
        plt.grid(True, alpha=0.3)
    
    def _create_plotly_line_chart(self, data: Dict[str, Any]) -> go.Figure:
        """Create line chart with Plotly"""
        x = data.get('x', [])
        y = data.get('y', [])
        title = data.get('title', 'Line Chart')
        
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=x, y=y, mode='lines+markers', name='Data'))
        fig.update_layout(
            title=title,
            xaxis_title=data.get('xlabel', 'X Axis'),
            yaxis_title=data.get('ylabel', 'Y Axis'),
            template='plotly_white'
        )
        return fig
    
    def _create_plotly_bar_chart(self, data: Dict[str, Any]) -> go.Figure:
        """Create bar chart with Plotly"""
        x = data.get('x', [])
        y = data.get('y', [])
        title = data.get('title', 'Bar Chart')
        
        fig = go.Figure(data=[go.Bar(x=x, y=y)])
        fig.update_layout(
            title=title,
            xaxis_title=data.get('xlabel', 'Categories'),
            yaxis_title=data.get('ylabel', 'Values'),
            template='plotly_white'
        )
        return fig
    
    def _create_plotly_pie_chart(self, data: Dict[str, Any]) -> go.Figure:
        """Create pie chart with Plotly"""
        labels = data.get('labels', [])
        values = data.get('values', [])
        title = data.get('title', 'Pie Chart')
        
        fig = go.Figure(data=[go.Pie(labels=labels, values=values)])
        fig.update_layout(title=title)
        return fig
    
    def _create_plotly_scatter_chart(self, data: Dict[str, Any]) -> go.Figure:
        """Create scatter chart with Plotly"""
        x = data.get('x', [])
        y = data.get('y', [])
        title = data.get('title', 'Scatter Chart')
        
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=x, y=y, mode='markers', name='Data'))
        fig.update_layout(
            title=title,
            xaxis_title=data.get('xlabel', 'X Axis'),
            yaxis_title=data.get('ylabel', 'Y Axis'),
            template='plotly_white'
        )
        return fig
    
    def _create_plotly_histogram_chart(self, data: Dict[str, Any]) -> go.Figure:
        """Create histogram chart with Plotly"""
        values = data.get('values', [])
        title = data.get('title', 'Histogram')
        
        fig = go.Figure(data=[go.Histogram(x=values)])
        fig.update_layout(
            title=title,
            xaxis_title=data.get('xlabel', 'Values'),
            yaxis_title=data.get('ylabel', 'Frequency'),
            template='plotly_white'
        )
        return fig
    
    def get_available_chart_types(self) -> Dict[str, str]:
        """Get list of available chart types with descriptions"""
        return {
            "line": "Linijski grafik - prikazuje trendove kroz vreme",
            "bar": "Stubičasti grafik - upoređuje kategorije",
            "pie": "Kružni grafik - prikazuje udele",
            "scatter": "Rasipni grafik - prikazuje korelacije",
            "histogram": "Histogram - prikazuje distribuciju podataka"
        }
    
    def create_financial_dashboard(self, financial_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create comprehensive financial dashboard"""
        dashboard = {}
        
        # Income vs Expenses
        if 'income_expenses' in financial_data:
            fig = make_subplots(
                rows=2, cols=2,
                subplot_titles=('Prihodi vs Rashodi', 'Mesecni trend', 'Kategorije rashoda', 'Štednja'),
                specs=[[{"type": "bar"}, {"type": "scatter"}],
                       [{"type": "pie"}, {"type": "bar"}]]
            )
            
            # Add traces
            income_exp = financial_data['income_expenses']
            fig.add_trace(go.Bar(x=['Prihodi', 'Rashodi'], y=[income_exp['income'], income_exp['expenses']]), row=1, col=1)
            
            if 'monthly_trend' in financial_data:
                trend = financial_data['monthly_trend']
                fig.add_trace(go.Scatter(x=trend['months'], y=trend['values'], mode='lines+markers'), row=1, col=2)
            
            if 'expense_categories' in financial_data:
                categories = financial_data['expense_categories']
                fig.add_trace(go.Pie(labels=categories['labels'], values=categories['values']), row=2, col=1)
            
            if 'savings' in financial_data:
                savings = financial_data['savings']
                fig.add_trace(go.Bar(x=savings['months'], y=savings['values']), row=2, col=2)
            
            fig.update_layout(height=800, title_text="Finansijski Dashboard")
            dashboard['dashboard'] = fig.to_dict()
        
        return dashboard

chart_service = ChartService()
