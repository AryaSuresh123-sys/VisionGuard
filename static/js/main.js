

const CONFIG = {
    API_BASE_URL: '/api',
    TOAST_DURATION: 3000
};

const TrafficApp = {
    // 1. API Service Layer
    API: {
        async fetch(endpoint, options = {}) {
            const url = `${CONFIG.API_BASE_URL}${endpoint}`;
            const response = await fetch(url, options);
            if (!response.ok) throw new Error(`API Error: ${response.status}`);
            return await response.json();
        },

        // Camera Controls
        startCamera: () => TrafficApp.API.fetch('/camera/start', { method: 'POST' }),
        stopCamera: () => TrafficApp.API.fetch('/camera/stop', { method: 'POST' }),
        
        // Processing
        uploadImage: (formData) => TrafficApp.API.fetch('/upload/image', {
            method: 'POST',
            body: formData
        }),

        // Data Retrieval
        getStats: () => TrafficApp.API.fetch('/analytics/stats'),
        getViolations: (limit = 10) => TrafficApp.API.fetch(`/violations/recent?limit=${limit}`)
    },

    // 2. UI Components
    Toast: {
        show(msg, type = 'info') {
            const container = document.getElementById('toast-container');
            const toast = document.createElement('div');
            toast.className = `toast ${type}`;
            toast.innerHTML = `<i class="fas fa-info-circle"></i> <span>${msg}</span>`;
            container.appendChild(toast);
            setTimeout(() => toast.remove(), CONFIG.TOAST_DURATION);
        },
        success: (m) => TrafficApp.Toast.show(m, 'success'),
        error: (m) => TrafficApp.Toast.show(m, 'error')
    },

    // 3. Navigation Logic
    Navigation: {
        init() {
            document.querySelectorAll('.nav-link').forEach(link => {
                link.addEventListener('click', (e) => {
                    const page = e.currentTarget.getAttribute('data-page');
                    this.switchPage(page);
                });
            });
        },
        switchPage(pageId) {
            document.querySelectorAll('.page-section').forEach(s => s.classList.remove('active'));
            document.querySelectorAll('.nav-link').forEach(l => l.classList.remove('active'));
            
            const target = document.getElementById(`${pageId}-page`);
            if (target) target.classList.add('active');
            
            const activeLink = document.querySelector(`[data-page="${pageId}"]`);
            if (activeLink) activeLink.classList.add('active');
        }
    }
};

document.addEventListener('DOMContentLoaded', () => {
    TrafficApp.Navigation.init();
    LiveDetection.init();
    UploadManager.init();
});