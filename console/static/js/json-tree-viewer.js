/**
 * JSON Tree Viewer - Expandable tree view for JSON data
 */

class JSONTreeViewer {
    constructor() {
        this.expandedNodes = new Set();
    }

    /**
     * Render JSON as an expandable tree
     * @param {Object|Array} data - JSON data to render
     * @param {Array} changes - Optional array of changed fields
     * @returns {string} HTML string
     */
    render(data, changes = []) {
        if (typeof data === 'string') {
            try {
                data = JSON.parse(data);
            } catch (e) {
                return `<pre>${this.escapeHtml(data)}</pre>`;
            }
        }
        
        const changeMap = this.buildChangeMap(changes);
        return this.renderNode(data, '', changeMap);
    }

    /**
     * Build a map of changed fields for quick lookup
     */
    buildChangeMap(changes) {
        const map = {};
        changes.forEach(change => {
            map[change.field] = change;
        });
        return map;
    }

    /**
     * Render a single node (object, array, or primitive)
     */
    renderNode(value, path, changeMap, key = null) {
        const changeInfo = changeMap[path];
        const changeBadge = changeInfo ? this.renderChangeBadge(changeInfo) : '';
        
        if (value === null) {
            return `<span class="json-null">null${changeBadge}</span>`;
        }
        
        if (typeof value === 'boolean') {
            return `<span class="json-boolean">${value}${changeBadge}</span>`;
        }
        
        if (typeof value === 'number') {
            return `<span class="json-number">${value}${changeBadge}</span>`;
        }
        
        if (typeof value === 'string') {
            return `<span class="json-string">"${this.escapeHtml(value)}"${changeBadge}</span>`;
        }
        
        if (Array.isArray(value)) {
            return this.renderArray(value, path, changeMap);
        }
        
        if (typeof value === 'object') {
            return this.renderObject(value, path, changeMap);
        }
        
        return String(value);
    }

    /**
     * Render an array
     */
    renderArray(arr, path, changeMap) {
        if (arr.length === 0) {
            return '<span class="json-bracket">[]</span>';
        }
        
        const nodeId = `node-${this.generateId(path)}`;
        const isExpanded = this.expandedNodes.has(nodeId);
        
        let html = `
            <span class="json-array-toggle" onclick="jsonTreeViewer.toggle('${nodeId}')">
                <span class="toggle-icon">${isExpanded ? '▼' : '▶'}</span>
                <span class="json-bracket">[</span>
                <span class="json-length">${arr.length} items</span>
                <span class="json-bracket">]</span>
            </span>
        `;
        
        if (isExpanded) {
            html += '<div class="json-children">';
            arr.forEach((item, index) => {
                const itemPath = `${path}[${index}]`;
                html += `<div class="json-line">
                    <span class="json-key">${index}:</span>
                    ${this.renderNode(item, itemPath, changeMap)}
                </div>`;
            });
            html += '</div>';
        }
        
        return html;
    }

    /**
     * Render an object
     */
    renderObject(obj, path, changeMap) {
        const keys = Object.keys(obj);
        if (keys.length === 0) {
            return '<span class="json-bracket">{}</span>';
        }
        
        const nodeId = `node-${this.generateId(path)}`;
        const isExpanded = this.expandedNodes.has(nodeId);
        
        let html = `
            <span class="json-object-toggle" onclick="jsonTreeViewer.toggle('${nodeId}')">
                <span class="toggle-icon">${isExpanded ? '▼' : '▶'}</span>
                <span class="json-bracket">{</span>
                <span class="json-length">${keys.length} keys</span>
                <span class="json-bracket">}</span>
            </span>
        `;
        
        if (isExpanded) {
            html += '<div class="json-children">';
            keys.forEach(key => {
                const itemPath = path ? `${path}.${key}` : key;
                const changeInfo = changeMap[key];
                const changeBadge = changeInfo ? this.renderChangeBadge(changeInfo) : '';
                
                html += `<div class="json-line">
                    <span class="json-key">"${this.escapeHtml(key)}":</span>
                    ${this.renderNode(obj[key], itemPath, changeMap, key)}
                    ${changeBadge}
                </div>`;
            });
            html += '</div>';
        }
        
        return html;
    }

    /**
     * Render a change badge
     */
    renderChangeBadge(change) {
        const colors = {
            added: '#10b981',
            removed: '#ef4444',
            modified: '#f59e0b',
            renamed: '#f59e0b',
            inferred: '#3b82f6'
        };
        
        const labels = {
            added: '🟢 NEW',
            removed: '🔴 REMOVED',
            modified: '🟡 CHANGED',
            renamed: '🟡 RENAMED',
            inferred: '🔵 AI'
        };
        
        const color = colors[change.type] || '#6b7280';
        const label = labels[change.type] || change.type.toUpperCase();
        
        return ` <span class="change-badge" style="background: ${color};">${label}</span>`;
    }

    /**
     * Toggle expand/collapse
     */
    toggle(nodeId) {
        if (this.expandedNodes.has(nodeId)) {
            this.expandedNodes.delete(nodeId);
        } else {
            this.expandedNodes.add(nodeId);
        }
        
        // Re-render the tree
        // This would need to be handled by the parent component
        console.log('Toggle:', nodeId, 'Expanded:', this.expandedNodes.has(nodeId));
    }

    /**
     * Expand all nodes
     */
    expandAll() {
        // Add all nodes to expanded set
        document.querySelectorAll('[class*="toggle"]').forEach(el => {
            const onclick = el.getAttribute('onclick');
            if (onclick) {
                const match = onclick.match(/'([^']+)'/);
                if (match) {
                    this.expandedNodes.add(match[1]);
                }
            }
        });
    }

    /**
     * Collapse all nodes
     */
    collapseAll() {
        this.expandedNodes.clear();
    }

    /**
     * Helper: Generate unique ID for node
     */
    generateId(path) {
        return path.replace(/[^a-zA-Z0-9]/g, '_') || 'root';
    }

    /**
     * Helper: Escape HTML
     */
    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
}

// Create global instance
window.jsonTreeViewer = new JSONTreeViewer();

console.log('✅ JSON tree viewer loaded');
