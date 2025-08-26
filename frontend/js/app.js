// Finansijski Savetnik - Main JavaScript

// Global variables
let currentUser = null;
let currentConversationId = null;
let charts = {};

// API Base URL
const API_BASE = 'http://localhost:8000/api/v1';

// Initialize app
document.addEventListener('DOMContentLoaded', function() {
    checkAuthStatus();
    setupEventListeners();
});

// Check if user is authenticated
function checkAuthStatus() {
    const token = localStorage.getItem('token');
    if (token) {
        // Verify token with backend
        fetch(`${API_BASE}/auth/me`, {
            headers: {
                'Authorization': `Bearer ${token}`
            }
        })
        .then(response => {
            if (response.ok) {
                return response.json();
            } else {
                throw new Error('Token invalid');
            }
        })
        .then(user => {
            currentUser = user;
            showDashboard();
            loadDashboardData();
        })
        .catch(error => {
            console.error('Auth check failed:', error);
            localStorage.removeItem('token');
            showLoginPage();
        });
    } else {
        showLoginPage();
    }
}

// Setup event listeners
function setupEventListeners() {
    // HTMX event listeners
    document.body.addEventListener('htmx:afterRequest', function(event) {
        if (event.detail.xhr.status === 200) {
            const response = JSON.parse(event.detail.xhr.responseText);
            
            // Handle login success
            if (event.detail.pathInfo.requestPath.includes('/auth/login') && response.access_token) {
                localStorage.setItem('token', response.access_token);
                currentUser = response.user;
                showDashboard();
                loadDashboardData();
                hideModal('login-modal');
                showAlert('Uspešno ste se prijavili!', 'success');
            }
            
            // Handle registration success
            if (event.detail.pathInfo.requestPath.includes('/auth/register')) {
                hideModal('register-modal');
                showAlert('Uspešno ste se registrovali! Sada se možete prijaviti.', 'success');
            }
            
            // Handle document upload success
            if (event.detail.pathInfo.requestPath.includes('/documents/upload')) {
                hideModal('upload-modal');
                showAlert('Dokument je uspešno upload-ovan!', 'success');
                loadDocuments();
            }
        } else {
            showAlert('Greška: ' + event.detail.xhr.responseText, 'error');
        }
    });
    
    // Enter key for message input
    document.addEventListener('keypress', function(event) {
        if (event.key === 'Enter' && event.target.id === 'message-input') {
            sendMessage();
        }
    });
}

// Show login page
function showLoginPage() {
    document.getElementById('welcome-section').style.display = 'block';
    document.getElementById('dashboard').style.display = 'none';
    document.getElementById('auth-buttons').style.display = 'flex';
    document.getElementById('user-menu').style.display = 'none';
}

// Show dashboard
function showDashboard() {
    document.getElementById('welcome-section').style.display = 'none';
    document.getElementById('dashboard').style.display = 'block';
    document.getElementById('auth-buttons').style.display = 'none';
    document.getElementById('user-menu').style.display = 'flex';
    document.getElementById('user-name').textContent = currentUser.full_name;
}

// Load dashboard data
function loadDashboardData() {
    loadStats();
    loadConversations();
    loadDocuments();
    loadCharts();
    loadInvoices();
}

// Load statistics
function loadStats() {
    fetch(`${API_BASE}/documents/stats/summary`, {
        headers: getAuthHeaders()
    })
    .then(response => response.json())
    .then(stats => {
        document.getElementById('doc-count').textContent = stats.total_documents || 0;
    })
    .catch(error => console.error('Error loading stats:', error));
}

// Load conversations
function loadConversations() {
    fetch(`${API_BASE}/llm/conversations`, {
        headers: getAuthHeaders()
    })
    .then(response => response.json())
    .then(conversations => {
        const container = document.getElementById('conversations-list');
        container.innerHTML = '';
        
        conversations.forEach(conv => {
            const div = document.createElement('div');
            div.className = 'conversation-item';
            div.innerHTML = `
                <div class="conversation-title">${conv.title || 'Nova konverzacija'}</div>
                <div class="conversation-date">${new Date(conv.created_at).toLocaleDateString()}</div>
            `;
            div.onclick = () => loadConversation(conv.id);
            container.appendChild(div);
        });
        
        document.getElementById('conv-count').textContent = conversations.length;
    })
    .catch(error => console.error('Error loading conversations:', error));
}

// Load conversation messages
function loadConversation(conversationId) {
    currentConversationId = conversationId;
    
    fetch(`${API_BASE}/llm/conversations/${conversationId}/messages`, {
        headers: getAuthHeaders()
    })
    .then(response => response.json())
    .then(messages => {
        const container = document.getElementById('chat-messages');
        container.innerHTML = '';
        
        messages.forEach(message => {
            const div = document.createElement('div');
            div.className = `message ${message.role === 'user' ? 'user' : 'ai'}`;
            div.textContent = message.content;
            container.appendChild(div);
        });
        
        container.scrollTop = container.scrollHeight;
    })
    .catch(error => console.error('Error loading messages:', error));
}

// Send message
function sendMessage() {
    const input = document.getElementById('message-input');
    const message = input.value.trim();
    
    if (!message) return;
    
    // Add user message to chat
    addMessageToChat(message, 'user');
    input.value = '';
    
    // Send to API
    fetch(`${API_BASE}/llm/chat`, {
        method: 'POST',
        headers: {
            ...getAuthHeaders(),
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            message: message,
            conversation_id: currentConversationId
        })
    })
    .then(response => response.json())
    .then(data => {
        addMessageToChat(data.response, 'ai');
        if (!currentConversationId) {
            currentConversationId = data.conversation_id;
            loadConversations();
        }
    })
    .catch(error => {
        console.error('Error sending message:', error);
        showAlert('Greška pri slanju poruke', 'error');
    });
}

// Add message to chat
function addMessageToChat(content, role) {
    const container = document.getElementById('chat-messages');
    const div = document.createElement('div');
    div.className = `message ${role}`;
    div.textContent = content;
    container.appendChild(div);
    container.scrollTop = container.scrollHeight;
}

// Start new conversation
function startNewConversation() {
    currentConversationId = null;
    document.getElementById('chat-messages').innerHTML = '';
}

// Load documents
function loadDocuments() {
    fetch(`${API_BASE}/documents/`, {
        headers: getAuthHeaders()
    })
    .then(response => response.json())
    .then(documents => {
        const container = document.getElementById('documents-list');
        container.innerHTML = '';
        
        documents.forEach(doc => {
            const div = document.createElement('div');
            div.className = 'card';
            div.innerHTML = `
                <div class="card-header">
                    <i class="fas fa-file-alt"></i>
                    ${doc.title}
                </div>
                <div class="card-body">
                    <p><strong>Tip:</strong> ${doc.file_type}</p>
                    <p><strong>Veličina:</strong> ${formatFileSize(doc.file_size)}</p>
                    <p><strong>Datum:</strong> ${new Date(doc.created_at).toLocaleDateString()}</p>
                </div>
                <div class="card-actions">
                    <button class="btn btn-primary" onclick="analyzeDocument(${doc.id})">
                        <i class="fas fa-search"></i> Analiziraj
                    </button>
                    <button class="btn btn-secondary" onclick="downloadDocument(${doc.id})">
                        <i class="fas fa-download"></i> Preuzmi
                    </button>
                    <button class="btn btn-danger" onclick="deleteDocument(${doc.id})">
                        <i class="fas fa-trash"></i> Obriši
                    </button>
                </div>
            `;
            container.appendChild(div);
        });
    })
    .catch(error => console.error('Error loading documents:', error));
}

// Load charts
function loadCharts() {
    fetch(`${API_BASE}/charts/`, {
        headers: getAuthHeaders()
    })
    .then(response => response.json())
    .then(chartsData => {
        const container = document.getElementById('charts-list');
        container.innerHTML = '';
        
        chartsData.forEach(chart => {
            const div = document.createElement('div');
            div.className = 'chart-container';
            div.innerHTML = `
                <h3>${chart.title}</h3>
                <canvas id="chart-${chart.id}"></canvas>
                <div class="mt-4">
                    <button class="btn btn-primary" onclick="downloadChart(${chart.id})">
                        <i class="fas fa-download"></i> Preuzmi
                    </button>
                    <button class="btn btn-danger" onclick="deleteChart(${chart.id})">
                        <i class="fas fa-trash"></i> Obriši
                    </button>
                </div>
            `;
            container.appendChild(div);
            
            // Create chart
            createChartCanvas(chart);
        });
        
        document.getElementById('chart-count').textContent = chartsData.length;
    })
    .catch(error => console.error('Error loading charts:', error));
}

// Load invoices
function loadInvoices() {
    fetch(`${API_BASE}/invoices/`, {
        headers: getAuthHeaders()
    })
    .then(response => response.json())
    .then(invoices => {
        const container = document.getElementById('invoices-list');
        container.innerHTML = '';
        
        invoices.forEach(invoice => {
            const div = document.createElement('div');
            div.className = 'card';
            div.innerHTML = `
                <div class="card-header">
                    <i class="fas fa-receipt"></i>
                    Faktura ${invoice.invoice_number}
                </div>
                <div class="card-body">
                    <p><strong>Klijent:</strong> ${invoice.client_name}</p>
                    <p><strong>Iznos:</strong> ${invoice.amount} ${invoice.currency}</p>
                    <p><strong>Status:</strong> ${invoice.status}</p>
                    <p><strong>Datum:</strong> ${new Date(invoice.issue_date).toLocaleDateString()}</p>
                </div>
                <div class="card-actions">
                    <button class="btn btn-primary" onclick="downloadInvoice(${invoice.id})">
                        <i class="fas fa-download"></i> PDF
                    </button>
                    <button class="btn btn-secondary" onclick="sendInvoice(${invoice.id})">
                        <i class="fas fa-envelope"></i> Pošalji
                    </button>
                    <button class="btn btn-danger" onclick="deleteInvoice(${invoice.id})">
                        <i class="fas fa-trash"></i> Obriši
                    </button>
                </div>
            `;
            container.appendChild(div);
        });
        
        document.getElementById('invoice-count').textContent = invoices.length;
    })
    .catch(error => console.error('Error loading invoices:', error));
}

// Tab navigation
function showTab(tabName) {
    // Hide all tab contents
    document.querySelectorAll('.tab-content').forEach(content => {
        content.classList.remove('active');
    });
    
    // Remove active class from all tab buttons
    document.querySelectorAll('.tab-button').forEach(button => {
        button.classList.remove('active');
    });
    
    // Show selected tab content
    document.getElementById(tabName + '-tab').classList.add('active');
    
    // Add active class to clicked button
    event.target.classList.add('active');
    
    // Load data for the tab
    switch(tabName) {
        case 'documents':
            loadDocuments();
            break;
        case 'charts':
            loadCharts();
            break;
        case 'invoices':
            loadInvoices();
            break;
    }
}

// Modal functions
function showModal(modalId) {
    document.getElementById(modalId).classList.add('active');
}

function hideModal(modalId) {
    document.getElementById(modalId).classList.remove('active');
}

function showLoginModal() {
    showModal('login-modal');
}

function hideLoginModal() {
    hideModal('login-modal');
}

function showRegisterModal() {
    showModal('register-modal');
}

function hideRegisterModal() {
    hideModal('register-modal');
}

function showUploadModal() {
    showModal('upload-modal');
}

function hideUploadModal() {
    hideModal('upload-modal');
}

function showChartModal() {
    showModal('chart-modal');
}

function hideChartModal() {
    hideModal('chart-modal');
}

function showInvoiceModal() {
    showModal('invoice-modal');
}

function hideInvoiceModal() {
    hideModal('invoice-modal');
}

// Create chart
function createChart() {
    const title = document.getElementById('chart-title').value;
    const chartType = document.getElementById('chart-type').value;
    const chartData = document.getElementById('chart-data').value;
    
    try {
        const data = JSON.parse(chartData);
        
        fetch(`${API_BASE}/charts/`, {
            method: 'POST',
            headers: {
                ...getAuthHeaders(),
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                title: title,
                chart_type: chartType,
                data: data
            })
        })
        .then(response => response.json())
        .then(result => {
            hideChartModal();
            showAlert('Grafikon je uspešno kreiran!', 'success');
            loadCharts();
        })
        .catch(error => {
            showAlert('Greška pri kreiranju grafikona', 'error');
        });
    } catch (error) {
        showAlert('Neispravan JSON format podataka', 'error');
    }
}

// Create invoice
function createInvoice() {
    const clientName = document.getElementById('client-name').value;
    const clientEmail = document.getElementById('client-email').value;
    const amount = document.getElementById('invoice-amount').value;
    const currency = document.getElementById('invoice-currency').value;
    const description = document.getElementById('invoice-description').value;
    
    fetch(`${API_BASE}/invoices/`, {
        method: 'POST',
        headers: {
            ...getAuthHeaders(),
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            client_name: clientName,
            client_email: clientEmail,
            amount: parseFloat(amount),
            currency: currency,
            description: description
        })
    })
    .then(response => response.json())
    .then(result => {
        hideInvoiceModal();
        showAlert('Faktura je uspešno kreirana!', 'success');
        loadInvoices();
    })
    .catch(error => {
        showAlert('Greška pri kreiranju fakture', 'error');
    });
}

// Invoke agent
function invokeAgent(agentType) {
    const task = prompt('Unesite zadatak za agenta:');
    if (!task) return;
    
    fetch(`${API_BASE}/agents/invoke`, {
        method: 'POST',
        headers: {
            ...getAuthHeaders(),
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            agent_type: agentType,
            task: task,
            parameters: {}
        })
    })
    .then(response => response.json())
    .then(result => {
        if (result.success) {
            showAlert(`Agent ${agentType} je uspešno pozvan!`, 'success');
            // You could show the result in a modal or add it to chat
        } else {
            showAlert(`Greška: ${result.error}`, 'error');
        }
    })
    .catch(error => {
        showAlert('Greška pri pozivanju agenta', 'error');
    });
}

// Document actions
function analyzeDocument(docId) {
    fetch(`${API_BASE}/documents/${docId}/analyze`, {
        method: 'POST',
        headers: getAuthHeaders()
    })
    .then(response => response.json())
    .then(result => {
        showAlert('Analiza dokumenta je završena!', 'success');
        // You could show the analysis in a modal
    })
    .catch(error => {
        showAlert('Greška pri analizi dokumenta', 'error');
    });
}

function downloadDocument(docId) {
    window.open(`${API_BASE}/documents/${docId}/download`, '_blank');
}

function deleteDocument(docId) {
    if (confirm('Da li ste sigurni da želite da obrišete ovaj dokument?')) {
        fetch(`${API_BASE}/documents/${docId}`, {
            method: 'DELETE',
            headers: getAuthHeaders()
        })
        .then(response => {
            if (response.ok) {
                showAlert('Dokument je uspešno obrisan!', 'success');
                loadDocuments();
            } else {
                showAlert('Greška pri brisanju dokumenta', 'error');
            }
        })
        .catch(error => {
            showAlert('Greška pri brisanju dokumenta', 'error');
        });
    }
}

// Chart actions
function downloadChart(chartId) {
    window.open(`${API_BASE}/charts/${chartId}/download`, '_blank');
}

function deleteChart(chartId) {
    if (confirm('Da li ste sigurni da želite da obrišete ovaj grafikon?')) {
        fetch(`${API_BASE}/charts/${chartId}`, {
            method: 'DELETE',
            headers: getAuthHeaders()
        })
        .then(response => {
            if (response.ok) {
                showAlert('Grafikon je uspešno obrisan!', 'success');
                loadCharts();
            } else {
                showAlert('Greška pri brisanju grafikona', 'error');
            }
        })
        .catch(error => {
            showAlert('Greška pri brisanju grafikona', 'error');
        });
    }
}

// Invoice actions
function downloadInvoice(invoiceId) {
    window.open(`${API_BASE}/invoices/${invoiceId}/download`, '_blank');
}

function sendInvoice(invoiceId) {
    fetch(`${API_BASE}/invoices/${invoiceId}/send`, {
        method: 'POST',
        headers: getAuthHeaders()
    })
    .then(response => response.json())
    .then(result => {
        showAlert('Faktura je uspešno poslata!', 'success');
    })
    .catch(error => {
        showAlert('Greška pri slanju fakture', 'error');
    });
}

function deleteInvoice(invoiceId) {
    if (confirm('Da li ste sigurni da želite da obrišete ovu fakturu?')) {
        fetch(`${API_BASE}/invoices/${invoiceId}`, {
            method: 'DELETE',
            headers: getAuthHeaders()
        })
        .then(response => {
            if (response.ok) {
                showAlert('Faktura je uspešno obrisana!', 'success');
                loadInvoices();
            } else {
                showAlert('Greška pri brisanju fakture', 'error');
            }
        })
        .catch(error => {
            showAlert('Greška pri brisanju fakture', 'error');
        });
    }
}

// Logout
function logout() {
    localStorage.removeItem('token');
    currentUser = null;
    currentConversationId = null;
    showLoginPage();
    showAlert('Uspešno ste se odjavili!', 'success');
}

// Utility functions
function getAuthHeaders() {
    const token = localStorage.getItem('token');
    return {
        'Authorization': `Bearer ${token}`,
        'Content-Type': 'application/json'
    };
}

function showAlert(message, type) {
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type}`;
    alertDiv.textContent = message;
    
    document.body.appendChild(alertDiv);
    
    setTimeout(() => {
        alertDiv.remove();
    }, 5000);
}

function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

function createChartCanvas(chart) {
    const canvas = document.getElementById(`chart-${chart.id}`);
    if (!canvas) return;
    
    const ctx = canvas.getContext('2d');
    
    // Destroy existing chart if it exists
    if (charts[chart.id]) {
        charts[chart.id].destroy();
    }
    
    // Create new chart
    charts[chart.id] = new Chart(ctx, {
        type: chart.chart_type,
        data: chart.data,
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                title: {
                    display: true,
                    text: chart.title
                }
            }
        }
    });
}

// Close modals when clicking outside
document.addEventListener('click', function(event) {
    if (event.target.classList.contains('modal')) {
        event.target.classList.remove('active');
    }
});

// Close modals with escape key
document.addEventListener('keydown', function(event) {
    if (event.key === 'Escape') {
        document.querySelectorAll('.modal.active').forEach(modal => {
            modal.classList.remove('active');
        });
    }
});

