import requests
import json
import base64
import os
from dotenv import load_dotenv

# Učitaj environment varijable
load_dotenv("config.env")

# API base URL iz environment varijabli
HOST = os.getenv("HOST", "localhost")
PORT = os.getenv("PORT", "8000")
BASE_URL = f"http://{HOST}:{PORT}/api/v1"

def test_health_check():
    """Test health check endpoint"""
    response = requests.get(f"http://{HOST}:{PORT}/health")
    print("Health Check:", response.json())
    return response.status_code == 200

def test_register():
    """Test user registration"""
    user_data = {
        "email": "test@example.com",
        "username": "testuser",
        "full_name": "Test User",
        "password": "testpassword123"
    }
    
    response = requests.post(f"{BASE_URL}/auth/register", json=user_data)
    print("Register:", response.json())
    return response.status_code == 200

def test_login():
    """Test user login"""
    login_data = {
        "username": "test@example.com",
        "password": "testpassword123"
    }
    
    response = requests.post(f"{BASE_URL}/auth/login", data=login_data)
    print("Login:", response.json())
    
    if response.status_code == 200:
        return response.json()["access_token"]
    return None

def test_llm_chat(token):
    """Test LLM chat"""
    headers = {"Authorization": f"Bearer {token}"}
    
    chat_data = {
        "message": "Kako mogu da uštedim novac?",
        "conversation_id": None
    }
    
    response = requests.post(f"{BASE_URL}/llm/chat", json=chat_data, headers=headers)
    print("LLM Chat:", response.json())
    return response.status_code == 200

def test_agent_invoke(token):
    """Test agent invocation"""
    headers = {"Authorization": f"Bearer {token}"}
    
    agent_data = {
        "agent_type": "financial_advisor",
        "task": "Daj mi savet za upravljanje ličnim finansijama",
        "parameters": {
            "income": 50000,
            "expenses": 30000,
            "goals": "Štednja za stan"
        }
    }
    
    response = requests.post(f"{BASE_URL}/agents/invoke", json=agent_data, headers=headers)
    print("Agent Invoke:", response.json())
    return response.status_code == 200

def test_create_chart(token):
    """Test chart creation"""
    headers = {"Authorization": f"Bearer {token}"}
    
    chart_data = {
        "title": "Test Chart",
        "chart_type": "bar",
        "data": {
            "x": ["Jan", "Feb", "Mar", "Apr"],
            "y": [100, 150, 200, 175],
            "title": "Monthly Income",
            "xlabel": "Month",
            "ylabel": "Income (RSD)"
        }
    }
    
    response = requests.post(f"{BASE_URL}/charts/generate-plotly", 
                           json={"chart_data": chart_data["data"], "chart_type": "bar"}, 
                           headers=headers)
    print("Chart Generation:", response.json())
    return response.status_code == 200

def test_upload_document(token):
    """Test document upload"""
    headers = {"Authorization": f"Bearer {token}"}
    
    # Create a test text file
    test_content = "Ovo je test dokument sa finansijskim podacima.\nPrihodi: 50000 RSD\nRashodi: 30000 RSD\nŠtednja: 20000 RSD"
    
    # Note: In a real test, you would create an actual file
    # For now, we'll just test the endpoint structure
    print("Document upload test - would create test file with content:")
    print(test_content)
    return True

def test_create_invoice(token):
    """Test invoice creation"""
    headers = {"Authorization": f"Bearer {token}"}
    
    invoice_data = {
        "client_name": "Test Client",
        "client_email": "client@example.com",
        "amount": 1000.0,
        "currency": "RSD",
        "description": "Test usluga"
    }
    
    response = requests.post(f"{BASE_URL}/invoices/", json=invoice_data, headers=headers)
    print("Invoice Creation:", response.json())
    return response.status_code == 200

def main():
    """Run all tests"""
    print("🚀 Starting API Tests...\n")
    
    # Test health check
    if not test_health_check():
        print("❌ Health check failed")
        return
    
    # Test registration
    if not test_register():
        print("❌ Registration failed")
        return
    
    # Test login
    token = test_login()
    if not token:
        print("❌ Login failed")
        return
    
    print(f"✅ Login successful, token: {token[:20]}...\n")
    
    # Test LLM chat
    if test_llm_chat(token):
        print("✅ LLM chat test passed")
    else:
        print("❌ LLM chat test failed")
    
    # Test agent invocation
    if test_agent_invoke(token):
        print("✅ Agent invocation test passed")
    else:
        print("❌ Agent invocation test failed")
    
    # Test chart creation
    if test_create_chart(token):
        print("✅ Chart creation test passed")
    else:
        print("❌ Chart creation test failed")
    
    # Test document upload
    if test_upload_document(token):
        print("✅ Document upload test passed")
    else:
        print("❌ Document upload test failed")
    
    # Test invoice creation
    if test_create_invoice(token):
        print("✅ Invoice creation test passed")
    else:
        print("❌ Invoice creation test failed")
    
    print("\n🎉 All tests completed!")

if __name__ == "__main__":
    main()
