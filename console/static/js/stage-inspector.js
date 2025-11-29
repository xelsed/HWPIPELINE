/**
 * Stage Inspector - Shows detailed information about pipeline stages
 * Displays as a sliding drawer from the right side
 */

class StageInspector {
    constructor() {
        this.isOpen = false;
        this.currentStep = null;
        this.currentRunId = null;
        this.createDrawer();
    }

    /**
     * Create the drawer HTML element
     */
    createDrawer() {
        const drawer = document.createElement('div');
        drawer.id = 'stage-inspector';
        drawer.className = 'stage-inspector';
        drawer.innerHTML = `
            <div class="inspector-overlay"></div>
            <div class="inspector-drawer">
                <div class="inspector-header">
                    <h2 class="inspector-title">Stage Details</h2>
                    <button class="inspector-close" onclick="stageInspector.close()">✕</button>
                </div>
                <div class="inspector-content">
                    <div class="loading">Loading...</div>
                </div>
            </div>
        `;
        document.body.appendChild(drawer);
        
        // Close on overlay click
        drawer.querySelector('.inspector-overlay').addEventListener('click', () => this.close());
    }

    /**
     * Open inspector for a specific step
     */
    async open(stepName, runId = 1) {
        this.currentStep = stepName;
        this.currentRunId = runId;
        this.isOpen = true;
        
        const inspector = document.getElementById('stage-inspector');
        inspector.classList.add('active');
        document.body.style.overflow = 'hidden'; // Prevent background scroll
        
        // Load step data
        await this.loadStepData(runId, stepName);
    }

    /**
     * Close inspector
     */
    close() {
        this.isOpen = false;
        const inspector = document.getElementById('stage-inspector');
        inspector.classList.remove('active');
        document.body.style.overflow = ''; // Restore scroll
    }

    /**
     * Load and display step data
     */
    async loadStepData(runId, stepName) {
        const content = document.querySelector('.inspector-content');
        content.innerHTML = '<div class="loading">Loading step data...</div>';
        
        try {
            // Fetch step details
            const response = await fetch(`/api/runs/${runId}/steps/${stepName}`);
            const data = await response.json();
            
            if (data.error) {
                content.innerHTML = `<div class="error">Error: ${data.error}</div>`;
                return;
            }
            
            // Render step details
            this.renderStepDetails(data);
            
        } catch (error) {
            content.innerHTML = `<div class="error">Failed to load step data: ${error.message}</div>`;
        }
    }

    /**
     * Render step details in the drawer
     */
    renderStepDetails(data) {
        const step = data.step;
        const transformations = data.transformations || [];
        
        const content = document.querySelector('.inspector-content');
        
        // Build HTML
        let html = `
            <div class="step-overview">
                <h3>${this.formatStepName(step.step_name)}</h3>
                <div class="step-meta">
                    <div class="meta-item">
                        <span class="label">Status:</span>
                        <span class="value status-${step.status}">${step.status}</span>
                    </div>
                    ${step.duration_ms ? `
                    <div class="meta-item">
                        <span class="label">Duration:</span>
                        <span class="value">${(step.duration_ms / 1000).toFixed(2)}s</span>
                    </div>
                    ` : ''}
                    ${step.input_size ? `
                    <div class="meta-item">
                        <span class="label">Input Size:</span>
                        <span class="value">${this.formatBytes(step.input_size)}</span>
                    </div>
                    ` : ''}
                    ${step.output_size ? `
                    <div class="meta-item">
                        <span class="label">Output Size:</span>
                        <span class="value">${this.formatBytes(step.output_size)}</span>
                    </div>
                    ` : ''}
                </div>
            </div>
        `;
        
        // AI Inferences (if available)
        if (step.inferences) {
            const inferences = JSON.parse(step.inferences);
            if (inferences.length > 0) {
                html += `
                    <div class="section">
                        <h4>🧠 AI Inferences (${inferences.length})</h4>
                        <div class="inferences">
                            ${inferences.map(inf => `
                                <div class="inference-card">
                                    <div class="inference-header">
                                        <span class="field-name">${inf.field}</span>
                                        <span class="confidence-badge confidence-${inf.confidence || 'unknown'}">
                                            ${(inf.confidence || 'unknown').toUpperCase()}
                                        </span>
                                    </div>
                                    <div class="inference-body">
                                        <div class="inference-row">
                                            <span class="label">Mentioned:</span>
                                            <span class="value">"${inf.mentioned_text || 'N/A'}"</span>
                                        </div>
                                        <div class="inference-row">
                                            <span class="label">Inferred:</span>
                                            <span class="value inferred">${inf.inferred_value}</span>
                                        </div>
                                        ${inf.reasoning ? `
                                        <div class="inference-reasoning">
                                            <strong>Reasoning:</strong> ${inf.reasoning}
                                        </div>
                                        ` : ''}
                                    </div>
                                </div>
                            `).join('')}
                        </div>
                    </div>
                `;
            }
        }
        
        // AI Details (if available)
        if (step.llm_model) {
            html += `
                <div class="section">
                    <h4>🤖 AI Model Details</h4>
                    <div class="ai-details">
                        <div class="meta-item">
                            <span class="label">Model:</span>
                            <span class="value">${step.llm_model}</span>
                        </div>
                        ${step.llm_tokens_in ? `
                        <div class="meta-item">
                            <span class="label">Tokens In:</span>
                            <span class="value">${step.llm_tokens_in.toLocaleString()}</span>
                        </div>
                        ` : ''}
                        ${step.llm_tokens_out ? `
                        <div class="meta-item">
                            <span class="label">Tokens Out:</span>
                            <span class="value">${step.llm_tokens_out.toLocaleString()}</span>
                        </div>
                        ` : ''}
                        ${step.llm_cost ? `
                        <div class="meta-item">
                            <span class="label">Cost:</span>
                            <span class="value">$${step.llm_cost.toFixed(4)}</span>
                        </div>
                        ` : ''}
                    </div>
                    
                    ${step.llm_prompt ? `
                    <div class="code-block">
                        <div class="code-header">
                            <span>Prompt</span>
                            <button onclick="stageInspector.copyToClipboard('prompt')">Copy</button>
                        </div>
                        <pre id="prompt-content">${this.escapeHtml(step.llm_prompt.substring(0, 500))}${step.llm_prompt.length > 500 ? '...' : ''}</pre>
                    </div>
                    ` : ''}
                    
                    ${step.llm_response ? `
                    <div class="code-block">
                        <div class="code-header">
                            <span>Response</span>
                            <button onclick="stageInspector.copyToClipboard('response')">Copy</button>
                        </div>
                        <pre id="response-content">${this.escapeHtml(step.llm_response.substring(0, 500))}${step.llm_response.length > 500 ? '...' : ''}</pre>
                    </div>
                    ` : ''}
                </div>
            `;
        }
        
        // Transformations
        if (transformations.length > 0) {
            html += `
                <div class="section">
                    <h4>🔄 Field Transformations (${transformations.length})</h4>
                    <div class="transformations">
                        ${transformations.map(t => `
                            <div class="transform-item transform-${t.change_type}">
                                <div class="transform-header">
                                    <span class="badge badge-${t.change_type}">${t.change_type}</span>
                                    <span class="field-name">${t.field_name}</span>
                                </div>
                                ${t.old_value ? `<div class="old-value">Old: ${this.truncate(t.old_value, 100)}</div>` : ''}
                                ${t.new_value ? `<div class="new-value">New: ${this.truncate(t.new_value, 100)}</div>` : ''}
                                ${t.reasoning ? `<div class="reasoning">Reason: ${t.reasoning}</div>` : ''}
                            </div>
                        `).join('')}
                    </div>
                </div>
            `;
        }
        
        // Data Snapshots with Visual Transformation View
        if (step.input_snapshot || step.output_snapshot) {
            html += `
                <div class="section">
                    <h4>📊 Data Transformation View</h4>
                    <div id="transformation-viewer-container"></div>
                    
                    <details class="raw-data-toggle">
                        <summary>View Raw JSON</summary>
                        ${step.input_snapshot ? `
                            <div class="code-block">
                                <div class="code-header"><span>Input</span></div>
                                <pre>${this.formatJSON(step.input_snapshot)}</pre>
                            </div>
                        ` : ''}
                        ${step.output_snapshot ? `
                            <div class="code-block">
                                <div class="code-header"><span>Output</span></div>
                                <pre>${this.formatJSON(step.output_snapshot)}</pre>
                            </div>
                        ` : ''}
                    </details>
                </div>
            `;
        }
        
        content.innerHTML = html;
        
        // Initialize Transformation Viewer if data available
        if ((step.input_snapshot || step.output_snapshot) && window.TransformationViewer) {
            const tvContainer = document.getElementById('transformation-viewer-container');
            if (tvContainer) {
                const viewer = new TransformationViewer('transformation-viewer-container');
                let inputData = null;
                let outputData = null;
                
                try {
                    inputData = step.input_snapshot ? JSON.parse(step.input_snapshot) : null;
                } catch (e) {
                    inputData = step.input_snapshot; // Keep as string if not JSON
                }
                
                try {
                    outputData = step.output_snapshot ? JSON.parse(step.output_snapshot) : null;
                } catch (e) {
                    outputData = step.output_snapshot;
                }
                
                // Parse inferences if available
                let inferences = [];
                if (step.inferences) {
                    try {
                        inferences = JSON.parse(step.inferences);
                    } catch (e) {}
                }
                
                viewer.show(inputData, outputData, inferences);
            }
        }
    }

    /**
     * Helper functions
     */
    formatStepName(name) {
        return name.charAt(0).toUpperCase() + name.slice(1);
    }

    formatBytes(bytes) {
        if (bytes < 1024) return bytes + ' B';
        if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(2) + ' KB';
        return (bytes / (1024 * 1024)).toFixed(2) + ' MB';
    }

    formatJSON(str) {
        try {
            const obj = JSON.parse(str);
            return this.escapeHtml(JSON.stringify(obj, null, 2));
        } catch {
            return this.escapeHtml(str);
        }
    }

    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    truncate(str, maxLen) {
        if (str.length <= maxLen) return str;
        return str.substring(0, maxLen) + '...';
    }

    copyToClipboard(type) {
        const el = document.getElementById(`${type}-content`);
        if (el) {
            navigator.clipboard.writeText(el.textContent);
            alert(`${type} copied to clipboard!`);
        }
    }
}

// Create global instance
window.stageInspector = new StageInspector();

console.log('✅ Stage inspector loaded');
