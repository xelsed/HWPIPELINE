/**
 * Transformation Viewer - Visualize AI Data Transformations
 * Shows before/after diff, field mappings, and AI inferences
 */

class TransformationViewer {
    constructor(containerId) {
        this.container = document.getElementById(containerId);
        this.transformData = null;
        this.injectStyles();
    }

    show(rawInput, structuredOutput, aiInferences = []) {
        this.transformData = { rawInput, structuredOutput, aiInferences };
        
        if (!this.container) {
            console.error('TransformationViewer: Container not found');
            return;
        }

        const fieldCount = this.countNestedFields(structuredOutput);
        const inputSize = typeof rawInput === 'string' ? rawInput.length : JSON.stringify(rawInput).length;

        this.container.innerHTML = `
            <div class="tv-wrapper">
                <div class="tv-header">
                    <h3 class="tv-title">🔄 Schema Transformation</h3>
                    <div class="tv-badges">
                        <span class="tv-badge tv-badge-green">+${fieldCount} fields extracted</span>
                        <span class="tv-badge tv-badge-purple">🧠 ${aiInferences.length} AI decisions</span>
                    </div>
                </div>

                <div class="tv-columns">
                    <div class="tv-col tv-col-input">
                        <div class="tv-col-header">
                            <span>📥 Raw Input</span>
                            <span class="tv-col-meta">${inputSize} chars</span>
                        </div>
                        <div class="tv-col-body">${this.renderRawInput(rawInput)}</div>
                    </div>

                    <div class="tv-col-arrow">
                        <div class="tv-arrow-icon">⚡</div>
                        <div class="tv-arrow-label">AI Transform</div>
                        <svg class="tv-arrow-svg" viewBox="0 0 40 100">
                            <path d="M20 0 L20 85 L10 75 M20 85 L30 75" stroke="#8b5cf6" stroke-width="2" fill="none"/>
                        </svg>
                    </div>

                    <div class="tv-col tv-col-output">
                        <div class="tv-col-header">
                            <span>📤 Structured Output</span>
                            <span class="tv-col-meta">${fieldCount} fields</span>
                        </div>
                        <div class="tv-col-body">${this.renderStructuredOutput(structuredOutput, aiInferences)}</div>
                    </div>
                </div>

                ${aiInferences.length > 0 ? this.renderAIDecisions(aiInferences) : ''}
            </div>
        `;
    }

    renderRawInput(data) {
        if (typeof data === 'string') {
            const highlighted = this.highlightPatterns(data);
            return `<div class="tv-raw-text">${highlighted}</div>`;
        }
        return `<pre class="tv-json">${this.prettyPrintJSON(data)}</pre>`;
    }

    highlightPatterns(text) {
        let result = this.escapeHtml(text);
        
        // Highlight dates (multiple formats)
        result = result.replace(/(\d{1,2}\/\d{1,2}\/\d{2,4}|\d{4}-\d{2}-\d{2})/g, 
            '<mark class="tv-hl tv-hl-date" title="Date detected">$1</mark>');
        
        // Highlight week references
        result = result.replace(/(Week\s*\d+|Assignment\s*\d+)/gi,
            '<mark class="tv-hl tv-hl-ref" title="Reference">$1</mark>');
        
        // Highlight URLs
        result = result.replace(/(https?:\/\/[^\s<"]+)/g,
            '<mark class="tv-hl tv-hl-url" title="URL">$1</mark>');

        return result;
    }

    renderStructuredOutput(data, inferences) {
        if (!data || typeof data !== 'object') {
            return '<div class="tv-empty">No structured data available</div>';
        }

        const inferenceFields = new Set(inferences.map(i => i.field).filter(Boolean));
        
        let html = '<div class="tv-fields">';
        html += this.renderFields(data, '', inferenceFields);
        html += '</div>';
        return html;
    }

    renderFields(obj, prefix, inferenceFields) {
        let html = '';
        
        for (const [key, value] of Object.entries(obj)) {
            const path = prefix ? `${prefix}.${key}` : key;
            const isInferred = inferenceFields.has(path) || inferenceFields.has(key);
            
            html += `<div class="tv-field ${isInferred ? 'tv-field-inferred' : ''}">
                <span class="tv-field-key">${key}</span>
                <span class="tv-field-sep">:</span>
                <span class="tv-field-val ${this.getValueTypeClass(value)}">${this.formatFieldValue(value)}</span>
                ${isInferred ? '<span class="tv-field-ai" title="AI inferred this value">🧠</span>' : ''}
            </div>`;
            
            if (value && typeof value === 'object' && !Array.isArray(value)) {
                html += `<div class="tv-field-nested">${this.renderFields(value, path, inferenceFields)}</div>`;
            }
        }
        
        return html;
    }

    renderAIDecisions(inferences) {
        return `
            <div class="tv-decisions">
                <h4 class="tv-decisions-title">🧠 AI Decisions Made</h4>
                <div class="tv-decision-grid">
                    ${inferences.map(inf => this.renderDecisionCard(inf)).join('')}
                </div>
            </div>
        `;
    }

    renderDecisionCard(inference) {
        const iconMap = {
            'extraction': '📤',
            'date_parse': '📅',
            'format': '🔄',
            'mapping': '🔗',
            'normalize': '📐',
            'default': '💡'
        };
        const icon = iconMap[inference.type] || iconMap['default'];
        
        return `
            <div class="tv-decision-card">
                <div class="tv-decision-header">
                    <span class="tv-decision-icon">${icon}</span>
                    <span class="tv-decision-type">${inference.type || 'inference'}</span>
                </div>
                <div class="tv-decision-field">${inference.field || 'general'}</div>
                ${inference.from || inference.to ? `
                    <div class="tv-decision-change">
                        ${inference.from ? `<span class="tv-from">"${inference.from}"</span>` : ''}
                        ${inference.from && inference.to ? ' → ' : ''}
                        ${inference.to ? `<span class="tv-to">"${inference.to}"</span>` : ''}
                    </div>
                ` : ''}
                ${inference.reasoning ? `<div class="tv-decision-reason">${inference.reasoning}</div>` : ''}
                ${inference.confidence != null ? `
                    <div class="tv-confidence">
                        <div class="tv-confidence-fill" style="width: ${inference.confidence * 100}%"></div>
                        <span>${Math.round(inference.confidence * 100)}%</span>
                    </div>
                ` : ''}
            </div>
        `;
    }

    prettyPrintJSON(obj) {
        const json = JSON.stringify(obj, null, 2);
        return this.escapeHtml(json);
    }

    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    formatFieldValue(val) {
        if (val === null) return 'null';
        if (val === undefined) return 'undefined';
        if (typeof val === 'boolean') return val ? '✓ true' : '✗ false';
        if (Array.isArray(val)) return `[${val.length} items]`;
        if (typeof val === 'object') return `{${Object.keys(val).length} fields}`;
        if (typeof val === 'string' && val.length > 40) return `"${val.substring(0, 40)}..."`;
        if (typeof val === 'string') return `"${val}"`;
        return String(val);
    }

    getValueTypeClass(val) {
        if (val === null || val === undefined) return 'tv-val-null';
        if (typeof val === 'boolean') return 'tv-val-bool';
        if (typeof val === 'number') return 'tv-val-num';
        if (typeof val === 'string') return 'tv-val-str';
        if (Array.isArray(val)) return 'tv-val-arr';
        return 'tv-val-obj';
    }

    countNestedFields(obj) {
        if (!obj || typeof obj !== 'object') return 0;
        let count = 0;
        const recurse = (o) => {
            for (const k in o) {
                count++;
                if (o[k] && typeof o[k] === 'object' && !Array.isArray(o[k])) {
                    recurse(o[k]);
                }
            }
        };
        recurse(obj);
        return count;
    }

    injectStyles() {
        if (document.getElementById('tv-styles')) return;
        
        const css = document.createElement('style');
        css.id = 'tv-styles';
        css.textContent = `
            .tv-wrapper { background: #fff; border-radius: 12px; box-shadow: 0 4px 20px rgba(0,0,0,0.08); overflow: hidden; }
            .tv-header { display: flex; justify-content: space-between; align-items: center; padding: 16px 20px; background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%); color: #fff; }
            .tv-title { margin: 0; font-size: 18px; }
            .tv-badges { display: flex; gap: 10px; }
            .tv-badge { padding: 4px 12px; border-radius: 20px; font-size: 12px; font-weight: 600; background: rgba(255,255,255,0.2); }
            .tv-badge-green { background: rgba(16,185,129,0.3); }
            .tv-badge-purple { background: rgba(139,92,246,0.3); }
            
            .tv-columns { display: grid; grid-template-columns: 1fr 80px 1fr; min-height: 300px; }
            .tv-col { padding: 16px; overflow: auto; max-height: 400px; }
            .tv-col-input { background: #fef9c3; }
            .tv-col-output { background: #d1fae5; }
            .tv-col-header { display: flex; justify-content: space-between; align-items: center; padding-bottom: 10px; border-bottom: 1px solid rgba(0,0,0,0.1); margin-bottom: 12px; font-weight: 600; }
            .tv-col-meta { font-size: 11px; color: #666; background: rgba(0,0,0,0.1); padding: 2px 8px; border-radius: 10px; }
            
            .tv-col-arrow { display: flex; flex-direction: column; align-items: center; justify-content: center; background: linear-gradient(to right, #fef9c3, #d1fae5); }
            .tv-arrow-icon { font-size: 28px; animation: tv-pulse 2s infinite; }
            .tv-arrow-label { font-size: 11px; font-weight: 600; color: #666; margin-top: 4px; }
            .tv-arrow-svg { width: 40px; height: 60px; margin-top: 10px; }
            @keyframes tv-pulse { 0%,100% { transform: scale(1); } 50% { transform: scale(1.15); } }
            
            .tv-raw-text { font-family: monospace; font-size: 12px; white-space: pre-wrap; line-height: 1.7; }
            .tv-hl { padding: 1px 4px; border-radius: 3px; }
            .tv-hl-date { background: #bfdbfe; }
            .tv-hl-ref { background: #bbf7d0; }
            .tv-hl-url { background: #ddd6fe; }
            
            .tv-json { font-size: 12px; margin: 0; background: transparent; white-space: pre-wrap; }
            
            .tv-fields { font-size: 13px; }
            .tv-field { display: flex; align-items: center; gap: 8px; padding: 6px 8px; border-radius: 6px; margin-bottom: 3px; }
            .tv-field:hover { background: rgba(0,0,0,0.05); }
            .tv-field-inferred { background: rgba(139,92,246,0.15); border-left: 3px solid #8b5cf6; }
            .tv-field-key { font-weight: 600; color: #374151; min-width: 90px; }
            .tv-field-sep { color: #9ca3af; }
            .tv-field-val { font-family: monospace; }
            .tv-field-ai { cursor: help; }
            .tv-field-nested { margin-left: 18px; padding-left: 12px; border-left: 2px solid #d1d5db; }
            
            .tv-val-str { color: #059669; }
            .tv-val-num { color: #dc2626; }
            .tv-val-bool { color: #2563eb; }
            .tv-val-null { color: #9ca3af; font-style: italic; }
            .tv-val-arr, .tv-val-obj { color: #7c3aed; }
            
            .tv-decisions { padding: 16px 20px; background: #f8fafc; border-top: 1px solid #e5e7eb; }
            .tv-decisions-title { margin: 0 0 12px; color: #374151; font-size: 15px; }
            .tv-decision-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 12px; }
            .tv-decision-card { background: #fff; border-radius: 8px; padding: 12px; border-left: 4px solid #8b5cf6; box-shadow: 0 1px 4px rgba(0,0,0,0.08); }
            .tv-decision-header { display: flex; align-items: center; gap: 6px; margin-bottom: 6px; }
            .tv-decision-icon { font-size: 16px; }
            .tv-decision-type { font-size: 10px; text-transform: uppercase; font-weight: 700; color: #6b7280; letter-spacing: 0.5px; }
            .tv-decision-field { font-weight: 600; color: #111827; margin-bottom: 6px; }
            .tv-decision-change { font-family: monospace; font-size: 12px; background: #f3f4f6; padding: 6px 10px; border-radius: 4px; margin-bottom: 6px; }
            .tv-from { color: #dc2626; text-decoration: line-through; }
            .tv-to { color: #059669; font-weight: 600; }
            .tv-decision-reason { font-size: 12px; color: #6b7280; font-style: italic; }
            .tv-confidence { position: relative; height: 18px; background: #e5e7eb; border-radius: 9px; margin-top: 8px; overflow: hidden; }
            .tv-confidence-fill { position: absolute; left: 0; top: 0; height: 100%; background: linear-gradient(90deg, #8b5cf6, #6366f1); }
            .tv-confidence span { position: absolute; left: 50%; top: 50%; transform: translate(-50%,-50%); font-size: 10px; font-weight: 600; }
        `;
        document.head.appendChild(css);
    }
}

window.TransformationViewer = TransformationViewer;

// Demo function to showcase the transformation viewer
window.demoTransformation = function() {
    // Create a modal container
    let modal = document.getElementById('tv-demo-modal');
    if (!modal) {
        modal = document.createElement('div');
        modal.id = 'tv-demo-modal';
        modal.style.cssText = `
            position: fixed; top: 0; left: 0; right: 0; bottom: 0; 
            background: rgba(0,0,0,0.7); z-index: 10000; 
            display: flex; align-items: center; justify-content: center; padding: 20px;
        `;
        modal.innerHTML = `
            <div style="background: white; border-radius: 12px; max-width: 1200px; width: 100%; max-height: 90vh; overflow: auto; position: relative;">
                <button onclick="document.getElementById('tv-demo-modal').remove()" 
                        style="position: absolute; top: 10px; right: 10px; background: #ef4444; color: white; border: none; width: 30px; height: 30px; border-radius: 50%; cursor: pointer; z-index: 10;">×</button>
                <div id="tv-demo-container"></div>
            </div>
        `;
        document.body.appendChild(modal);
    }
    
    const viewer = new TransformationViewer('tv-demo-container');
    
    // Sample raw input (simulating scraped HTML/text)
    const rawInput = `Week 3 - February 5, 2025
Introduction to Arrays and Loops

Instructor: Dan Shiffman

Assignment: Create a sketch that uses arrays to store and display multiple objects. 
Due: February 12, 2025

Requirements:
- Use at least one array with 10+ elements
- Implement a loop to iterate through the array
- Add interactivity (mouse or keyboard)

Resources:
- https://p5js.org/reference/#/p5/array
- Chapter 6 in Getting Started with p5.js`;

    // Sample structured output (what AI extracted)
    const structuredOutput = {
        title: "Introduction to Arrays and Loops",
        week_number: 3,
        instructor: "Dan Shiffman",
        due_date: "2025-02-12",
        description: "Create a sketch that uses arrays to store and display multiple objects",
        requirements: [
            "Use at least one array with 10+ elements",
            "Implement a loop to iterate through the array",
            "Add interactivity (mouse or keyboard)"
        ],
        resources: {
            documentation: "https://p5js.org/reference/#/p5/array",
            textbook: "Chapter 6 in Getting Started with p5.js"
        },
        course_id: "ICM-2025"
    };

    // Sample AI inferences
    const inferences = [
        {
            type: 'date_parse',
            field: 'due_date',
            from: 'February 12, 2025',
            to: '2025-02-12',
            reasoning: 'Converted natural language date to ISO format',
            confidence: 0.95
        },
        {
            type: 'extraction',
            field: 'week_number',
            from: 'Week 3',
            to: '3',
            reasoning: 'Extracted numeric week from title prefix',
            confidence: 0.99
        },
        {
            type: 'mapping',
            field: 'instructor',
            from: 'Dan Shiffman',
            to: 'Dan Shiffman',
            reasoning: 'Identified instructor from labeled line',
            confidence: 0.92
        },
        {
            type: 'normalize',
            field: 'course_id',
            to: 'ICM-2025',
            reasoning: 'Inferred course ID from source repository name',
            confidence: 0.85
        }
    ];

    viewer.show(rawInput, structuredOutput, inferences);
};

console.log('✅ Transformation Viewer loaded - use demoTransformation() to test');
