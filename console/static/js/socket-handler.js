/**
 * Socket.IO Handler for Real-Time Pipeline Updates
 * Manages WebSocket connection and event handling
 */

// Initialize Socket.IO connection
const socket = io();

// Connection status
socket.on('connect', function() {
    console.log('✅ Socket.IO connected');
    appendToLog('Connected to server', 'success');
});

socket.on('disconnect', function() {
    console.log('❌ Socket.IO disconnected');
    appendToLog('Disconnected from server', 'error');
});

socket.on('connect_error', function(error) {
    console.error('Socket.IO connection error:', error);
    appendToLog('Connection error', 'error');
});

// ============================================================
// PIPELINE EVENTS
// ============================================================

// Step started
socket.on('step_started', function(data) {
    console.log('Step started:', data);
    
    const stepEl = document.getElementById(`step-${data.step}`);
    if (stepEl) {
        stepEl.classList.remove('status-idle', 'status-success', 'status-error');
        stepEl.classList.add('status-running');
        stepEl.querySelector('.status-icon').textContent = '⏳';
    }
    
    appendToLog(`[${formatTime(data.timestamp)}] Starting ${data.step}...`, 'info');
});

// Step progress (optional - for streaming updates)
socket.on('step_progress', function(data) {
    console.log('Step progress:', data);
    appendToLog(`[${formatTime(data.timestamp)}] ${data.message}`, 'info');
});

// Step completed
socket.on('step_completed', function(data) {
    console.log('Step completed:', data);
    
    const stepEl = document.getElementById(`step-${data.step}`);
    if (stepEl) {
        stepEl.classList.remove('status-running');
        
        if (data.status === 'success') {
            stepEl.classList.add('status-success');
            stepEl.querySelector('.status-icon').textContent = '✓';
        } else {
            stepEl.classList.add('status-error');
            stepEl.querySelector('.status-icon').textContent = '✗';
        }
        
        // Update duration if element exists
        const durationEl = stepEl.querySelector('.duration');
        if (durationEl && data.duration_ms) {
            durationEl.textContent = `${(data.duration_ms / 1000).toFixed(1)}s`;
        }
    }
    
    // Log completion with summary
    const summaryText = data.summary ? 
        Object.entries(data.summary).map(([k, v]) => `${k}: ${v}`).join(', ') : 
        '';
    
    appendToLog(
        `[${formatTime(data.timestamp)}] ✓ ${data.step} completed (${(data.duration_ms / 1000).toFixed(1)}s)${summaryText ? ' - ' + summaryText : ''}`,
        'success'
    );
    
    // Trigger animation if function exists
    if (typeof animateDataFlow === 'function') {
        const nextStep = getNextStep(data.step);
        if (nextStep) {
            animateDataFlow(data.step, nextStep, data.data_size || 1000);
        }
    }
});

// Pipeline started
socket.on('pipeline_started', function(data) {
    console.log('Pipeline started:', data);
    appendToLog(`[${formatTime(data.timestamp)}] 🚀 Pipeline started: ${data.source}`, 'info');
    
    // Reset all steps to idle
    document.querySelectorAll('[id^="step-"]').forEach(el => {
        el.classList.remove('status-running', 'status-success', 'status-error');
        el.classList.add('status-idle');
        el.querySelector('.status-icon').textContent = '⊗';
    });
});

// Pipeline completed
socket.on('pipeline_completed', function(data) {
    console.log('Pipeline completed:', data);
    
    const status = data.status === 'success' ? '✅' : '❌';
    const cssClass = data.status === 'success' ? 'success' : 'error';
    
    appendToLog(
        `[${formatTime(data.timestamp)}] ${status} Pipeline ${data.status}: ${data.assignments_found || 0} assignments found`,
        cssClass
    );
});

// Source created (auto-created when pipeline runs without configured source)
socket.on('source_created', function(data) {
    console.log('Source created:', data);
    appendToLog(`[System] Auto-created source: ${data.name} (${data.url})`, 'info');
    
    // Reload the page to show the new source in sidebar
    // Or update the sidebar dynamically
    const sourcesPanel = document.querySelector('.sources-panel');
    if (sourcesPanel) {
        const noSourcesMsg = sourcesPanel.querySelector('.no-sources');
        if (noSourcesMsg) {
            noSourcesMsg.innerHTML = `
                <div class="source-item">
                    <span class="source-icon">📁</span>
                    <span class="source-name">${data.name}</span>
                </div>
            `;
        }
    }
    
    // Update stats if present
    const activeSourcesStat = document.getElementById('active-sources-count');
    if (activeSourcesStat) {
        activeSourcesStat.textContent = '1';
    }
});

// ============================================================
// HELPER FUNCTIONS
// ============================================================

/**
 * Append message to live log
 */
function appendToLog(message, type = 'info') {
    const logContainer = document.getElementById('live-log');
    if (!logContainer) return;
    
    const logEntry = document.createElement('div');
    logEntry.className = `log-entry log-${type}`;
    logEntry.textContent = message;
    
    // Add to log
    logContainer.appendChild(logEntry);
    
    // Auto-scroll to bottom
    logContainer.scrollTop = logContainer.scrollHeight;
    
    // Limit log entries to prevent memory issues
    const maxEntries = 100;
    while (logContainer.children.length > maxEntries) {
        logContainer.removeChild(logContainer.firstChild);
    }
}

/**
 * Format timestamp for display
 */
function formatTime(isoString) {
    const date = new Date(isoString);
    return date.toLocaleTimeString('en-US', { 
        hour12: false,
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit'
    });
}

/**
 * Get the next step in the pipeline
 */
function getNextStep(currentStep) {
    const steps = ['scrape', 'discover', 'extract', 'normalize', 'store'];
    const currentIndex = steps.indexOf(currentStep);
    return currentIndex >= 0 && currentIndex < steps.length - 1 ? 
        steps[currentIndex + 1] : null;
}

/**
 * Run pipeline step (called from UI buttons)
 */
function runPipelineStep(step, source) {
    console.log(`Running pipeline step: ${step} for source: ${source}`);
    
    fetch(`/api/pipeline/${step}`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ source: source })
    })
    .then(response => response.json())
    .then(data => {
        console.log(`Step ${step} response:`, data);
        if (data.status === 'error') {
            appendToLog(`Error in ${step}: ${data.message}`, 'error');
        }
    })
    .catch(error => {
        console.error(`Error running ${step}:`, error);
        appendToLog(`Error running ${step}: ${error.message}`, 'error');
    });
}

// Make functions available globally
window.runPipelineStep = runPipelineStep;
window.appendToLog = appendToLog;

console.log('✅ Socket.IO handler loaded');
