
const ReportsState = {
    violations: [],
    currentPage: 1,
    totalPages: 1,
    perPage: 20,
    totalRecords: 0,
    filters: {
        violation_type: '',
        number_plate: '',
        date_from: '',
        date_to: ''
    },
    sortBy: 'detection_date',
    sortOrder: 'desc'
};

async function loadReports() {
    try {
        document.getElementById('reportsBody').innerHTML = `
            <tr>
                <td colspan="8" class="no-data">
                    <div class="spinner" style="margin: 2rem auto;"></div>
                    Loading violations...
                </td>
            </tr>
        `;
        

        const params = new URLSearchParams({
            page: ReportsState.currentPage,
            per_page: ReportsState.perPage
        });
        
        // Add filters
        if (ReportsState.filters.violation_type) {
            params.append('violation_type', ReportsState.filters.violation_type);
        }
        if (ReportsState.filters.number_plate) {
            params.append('number_plate', ReportsState.filters.number_plate);
        }
        if (ReportsState.filters.date_from) {
            params.append('date_from', ReportsState.filters.date_from);
        }
        if (ReportsState.filters.date_to) {
            params.append('date_to', ReportsState.filters.date_to);
        }
        
        const response = await TrafficApp.apiRequest(`/reports/violations?${params}`);
        
        if (response.success) {
            ReportsState.violations = response.data;
            ReportsState.totalRecords = response.pagination.total;
            ReportsState.totalPages = response.pagination.pages;
            
            renderViolationsTable();
            updatePaginationControls();
        }
    } catch (error) {
        console.error('Failed to load reports:', error);
        TrafficApp.showToast('Failed to load violation reports', 'error');
        
        document.getElementById('reportsBody').innerHTML = `
            <tr>
                <td colspan="8" class="no-data">
                    <i class="fas fa-exclamation-triangle" style="color: #ef4444; font-size: 2rem; margin-bottom: 1rem; display: block;"></i>
                    Error loading reports. Please try again.
                </td>
            </tr>
        `;
    }
}

/**
 * Load statistics for dashboard
 */
async function loadStatistics() {
    try {
        const response = await TrafficApp.apiRequest('/reports/statistics?days=30');
        
        if (response.success && response.data) {
            updateStatisticsDisplay(response.data);
        }
    } catch (error) {
        console.error('Failed to load statistics:', error);
    }
}

// ==================== Render Functions ====================

/**
 * Render violations table
 */
function renderViolationsTable() {
    const tableBody = document.getElementById('reportsBody');
    
    if (ReportsState.violations.length === 0) {
        tableBody.innerHTML = `
            <tr>
                <td colspan="8" class="no-data">
                    <i class="fas fa-clipboard-check" style="color: #10b981; font-size: 2rem; margin-bottom: 1rem; display: block;"></i>
                    No violations found. ${Object.values(ReportsState.filters).some(v => v) ? 'Try adjusting your filters.' : 'The system is working correctly!'}
                </td>
            </tr>
        `;
        return;
    }
    
    tableBody.innerHTML = ReportsState.violations.map(v => `
        <tr data-id="${v.violation_id}">
            <td>
                <span class="violation-id">${v.violation_id}</span>
            </td>
            <td>
                <strong>${v.number_plate || 'Not Detected'}</strong>
            </td>
            <td>
                <span class="violation-badge ${getViolationBadgeClass(v.violation_type)}">
                    ${v.violation_type}
                </span>
            </td>
            <td>
                <div class="confidence-cell">
                    <div class="confidence-bar">
                        <div class="confidence-fill" style="width: ${v.detection_confidence}%"></div>
                    </div>
                    <span>${v.detection_confidence}%</span>
                </div>
            </td>
            <td>
                <span class="penalty-amount">₹${v.penalty_amount?.toLocaleString() || '500'}</span>
            </td>
            <td>
                <span class="date-cell">${TrafficApp.formatDate(v.detection_date)}</span>
            </td>
            <td>
                <span class="evidence-link" onclick="viewEvidence('${v.violation_id}')">
                    <i class="fas fa-image"></i> View
                </span>
            </td>
            <td>
                <div class="action-buttons">
                    <button class="btn btn-secondary btn-sm" onclick="viewViolationDetails('${v.violation_id}')" title="View Details">
                        <i class="fas fa-eye"></i>
                    </button>
                    <button class="btn btn-danger btn-sm" onclick="deleteViolation('${v.violation_id}')" title="Delete">
                        <i class="fas fa-trash"></i>
                    </button>
                </div>
            </td>
        </tr>
    `).join('');
}

/**
 * Update statistics display
 */
function updateStatisticsDisplay(data) {
    document.getElementById('totalViolations').textContent = data.total_violations || 0;
    
    // Count by type
    const byType = data.violations_by_type || [];
    const helmetCount = byType.find(v => v.type.includes('Helmet'))?.count || 0;
    const tripleCount = byType.find(v => v.type.includes('Triple'))?.count || 0;
    const redLightCount = byType.find(v => v.type.includes('Red') || v.type.includes('Signal'))?.count || 0;
    
    document.getElementById('noHelmetViolations').textContent = helmetCount;
    document.getElementById('tripleRidingViolations').textContent = tripleCount;
    document.getElementById('redLightViolations').textContent = redLightCount;
}

/**
 * Update pagination controls
 */
function updatePaginationControls() {
    const pageInfo = document.getElementById('pageInfo');
    const prevBtn = document.getElementById('prevPage');
    const nextBtn = document.getElementById('nextPage');
    
    pageInfo.textContent = `Page ${ReportsState.currentPage} of ${ReportsState.totalPages}`;
    
    prevBtn.disabled = ReportsState.currentPage <= 1;
    nextBtn.disabled = ReportsState.currentPage >= ReportsState.totalPages;
}

// ==================== Violation Details ====================

/**
 * View violation details
 */
async function viewViolationDetails(violationId) {
    try {
        const response = await TrafficApp.apiRequest(`/reports/violations/${violationId}`);
        
        if (response.success) {
            showViolationModal(response.data);
        }
    } catch (error) {
        TrafficApp.showToast('Failed to load violation details', 'error');
    }
}

/**
 * Show violation details modal
 */
function showViolationModal(violation) {
    const content = `
        <div class="modal-section">
            <h4>Violation Information</h4>
            <div class="modal-grid">
                <div class="modal-field">
                    <div class="label">Violation ID</div>
                    <div class="value">${violation.violation_id}</div>
                </div>
                <div class="modal-field">
                    <div class="label">Number Plate</div>
                    <div class="value">${violation.number_plate || 'Not Detected'}</div>
                </div>
                <div class="modal-field">
                    <div class="label">Violation Type</div>
                    <div class="value">${violation.violation_type}</div>
                </div>
                <div class="modal-field">
                    <div class="label">Violation Code</div>
                    <div class="value">${violation.violation_code}</div>
                </div>
                <div class="modal-field">
                    <div class="label">Confidence</div>
                    <div class="value">${violation.detection_confidence}%</div>
                </div>
                <div class="modal-field">
                    <div class="label">Penalty Amount</div>
                    <div class="value">₹${violation.penalty_amount?.toLocaleString() || '500'}</div>
                </div>
            </div>
        </div>
        
        <div class="modal-section">
            <h4>Detection Details</h4>
            <div class="modal-grid">
                <div class="modal-field">
                    <div class="label">Detection Date</div>
                    <div class="value">${TrafficApp.formatDate(violation.detection_date)}</div>
                </div>
                <div class="modal-field">
                    <div class="label">Location</div>
                    <div class="value">${violation.location || 'Not Specified'}</div>
                </div>
                <div class="modal-field">
                    <div class="label">Description</div>
                    <div class="value">${violation.description || 'N/A'}</div>
                </div>
                <div class="modal-field">
                    <div class="label">Status</div>
                    <div class="value">${violation.processed ? 'Processed' : 'Pending'}</div>
                </div>
            </div>
        </div>
        
        <div class="modal-section">
            <h4>Source File</h4>
            <div class="modal-field">
                <div class="label">File Path</div>
                <div class="value">${violation.source_file || 'N/A'}</div>
            </div>
        </div>
        
        ${violation.evidence_file ? `
        <div class="modal-section">
            <h4>Evidence</h4>
            <div class="evidence-images">
                ${violation.evidence_file ? `
                    <div class="evidence-item">
                        <img src="/evidence/${violation.evidence_file.split('/').pop()}" alt="Evidence" onerror="this.src='data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 100 100%22><text y=%22.9em%22 font-size=%2290%22>📷</text></svg>'">
                        <p>Vehicle Evidence</p>
                    </div>
                ` : ''}
                ${violation.cropped_plate ? `
                    <div class="evidence-item">
                        <img src="/evidence/${violation.cropped_plate.split('/').pop()}" alt="Number Plate" onerror="this.src='data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 100 100%22><text y=%22.9em%22 font-size=%2290%22>📋</text></svg>'">
                        <p>Number Plate</p>
                    </div>
                ` : ''}
            </div>
        </div>
        ` : ''}
    `;
    
    TrafficApp.showModal(`Violation: ${violation.violation_id}`, content);
}

/**
 * View evidence for violation
 */
async function viewEvidence(violationId) {
    viewViolationDetails(violationId);
}

// ==================== CRUD Operations ====================

/**
 * Delete violation
 */
async function deleteViolation(violationId) {
    if (!confirm(`Are you sure you want to delete violation ${violationId}?`)) {
        return;
    }
    
    try {
        const response = await TrafficApp.apiRequest(`/reports/violations/${violationId}`, {
            method: 'DELETE'
        });
        
        if (response.success) {
            TrafficApp.showToast('Violation deleted successfully', 'success');
            loadReports();
            loadStatistics();
        }
    } catch (error) {
        TrafficApp.showToast('Failed to delete violation', 'error');
    }
}

// ==================== Filtering ====================

/**
 * Apply filters
 */
function applyFilters() {
    ReportsState.filters = {
        violation_type: document.getElementById('filterViolationType').value,
        number_plate: document.getElementById('filterPlate').value,
        date_from: document.getElementById('filterDateFrom').value,
        date_to: document.getElementById('filterDateTo').value
    };
    
    ReportsState.currentPage = 1;
    loadReports();
}

/**
 * Clear filters
 */
function clearFilters() {
    document.getElementById('filterViolationType').value = '';
    document.getElementById('filterPlate').value = '';
    document.getElementById('filterDateFrom').value = '';
    document.getElementById('filterDateTo').value = '';
    
    ReportsState.filters = {
        violation_type: '',
        number_plate: '',
        date_from: '',
        date_to: ''
    };
    
    ReportsState.currentPage = 1;
    loadReports();
}

// ==================== Export ====================

/**
 * Export violations to CSV
 */
function exportViolations() {
    const params = new URLSearchParams();
    
    if (ReportsState.filters.violation_type) {
        params.append('violation_type', ReportsState.filters.violation_type);
    }
    if (ReportsState.filters.number_plate) {
        params.append('number_plate', ReportsState.filters.number_plate);
    }
    if (ReportsState.filters.date_from) {
        params.append('date_from', ReportsState.filters.date_from);
    }
    if (ReportsState.filters.date_to) {
        params.append('date_to', ReportsState.filters.date_to);
    }
    
    window.location.href = `/api/v1/export/violations?${params}`;
    TrafficApp.showToast('Export started. Download will begin shortly.', 'info');
}

// ==================== Pagination ====================

/**
 * Go to previous page
 */
function prevPage() {
    if (ReportsState.currentPage > 1) {
        ReportsState.currentPage--;
        loadReports();
    }
}

/**
 * Go to next page
 */
function nextPage() {
    if (ReportsState.currentPage < ReportsState.totalPages) {
        ReportsState.currentPage++;
        loadReports();
    }
}

// ==================== Helper Functions ====================

/**
 * Get violation badge class
 */
function getViolationBadgeClass(type) {
    if (!type) return 'helmet';
    
    type = type.toLowerCase();
    
    if (type.includes('helmet')) return 'helmet';
    if (type.includes('triple')) return 'triple';
    if (type.includes('red') || type.includes('signal')) return 'redlight';
    
    return 'helmet';
}

// ==================== Event Listeners ====================

/**
 * Initialize reports event listeners
 */
function initReportsEvents() {
    // Filter buttons
    document.getElementById('applyFilters')?.addEventListener('click', applyFilters);
    document.getElementById('clearFilters')?.addEventListener('click', clearFilters);
    document.getElementById('exportCSV')?.addEventListener('click', exportViolations);
    
    // Pagination
    document.getElementById('prevPage')?.addEventListener('click', prevPage);
    document.getElementById('nextPage')?.addEventListener('click', nextPage);
    
    // Enter key on filter inputs
    document.getElementById('filterPlate')?.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') applyFilters();
    });
}

// ==================== Initialization ====================

/**
 * Initialize reports module
 */
function initReports() {
    initReportsEvents();
    
    console.log('Reports module initialized');
}

// Run on DOM ready
document.addEventListener('DOMContentLoaded', initReports);

// Export for other modules
window.ReportsModule = {
    loadReports,
    loadStatistics,
    viewViolationDetails,
    applyFilters,
    clearFilters,
    exportViolations,
    ReportsState
};