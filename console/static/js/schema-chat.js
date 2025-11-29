/**
 * Schema Chat - Direct AI conversation for schema refinement
 * Allows users to chat with AI about how to transform/extract data
 */

class SchemaChat {
    constructor() {
        this.isOpen = false;
        this.messages = [];
        this.pipelineState = null;
        this.createModal();
    }

    createModal() {
        const modal = document.createElement('div');
        modal.id = 'schema-chat-modal';
        modal.className = 'schema-chat-modal';
        modal.innerHTML = `
            <div class="schema-chat-overlay" onclick="schemaChat.close()"></div>
            <div class="schema-chat-container">
                <div class="schema-chat-header">
                    <div class="schema-chat-title">
                        <span class="schema-chat-icon">🧠</span>
                        <h2>AI Schema Assistant</h2>
                    </div>
                    <div class="schema-chat-status" id="chat-status">Ready</div>
                    <button class="schema-chat-close" onclick="schemaChat.close()">×</button>
                </div>
                
                <div class="schema-chat-body">
                    <!-- Left: Current State -->
                    <div class="schema-chat-state">
                        <h3>📊 Current Pipeline State</h3>
                        <div class="state-tabs">
                            <button class="state-tab active" data-tab="raw">Raw Data</button>
                            <button class="state-tab" data-tab="schema">Schema</button>
                            <button class="state-tab" data-tab="extracted">Extracted</button>
                            <button class="state-tab" data-tab="learnings">Learnings</button>
                        </div>
                        <div class="state-content" id="state-content">
                            <div class="state-empty">Run a pipeline step to see data here</div>
                        </div>
                    </div>
                    
                    <!-- Right: Chat -->
                    <div class="schema-chat-conversation">
                        <div class="chat-messages" id="chat-messages">
                            <div class="chat-message chat-ai">
                                <div class="chat-avatar">🧠</div>
                                <div class="chat-bubble">
                                    <p>Hi! I'm your schema assistant. I can help you:</p>
                                    <ul>
                                        <li>📝 Understand how I'm extracting data</li>
                                        <li>🔧 Modify field mappings</li>
                                        <li>📅 Change date format parsing</li>
                                        <li>➕ Add new fields to extract</li>
                                        <li>🚫 Ignore certain data</li>
                                    </ul>
                                    <p>What would you like to change?</p>
                                </div>
                            </div>
                        </div>
                        
                        <div class="chat-input-area">
                            <div class="chat-suggestions" id="chat-suggestions">
                                <button onclick="schemaChat.sendSuggestion('Extract week number from titles')">📅 Extract week numbers</button>
                                <button onclick="schemaChat.sendSuggestion('Parse dates as MM/DD/YYYY format')">🔄 Change date format</button>
                                <button onclick="schemaChat.sendSuggestion('Add instructor field')">➕ Add instructor field</button>
                                <button onclick="schemaChat.sendSuggestion('What fields are you currently extracting?')">❓ Show current schema</button>
                            </div>
                            <div class="chat-input-wrapper">
                                <textarea id="chat-input" placeholder="Tell me how to change the schema extraction..." rows="2"></textarea>
                                <button onclick="schemaChat.sendMessage()" id="chat-send">Send</button>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        `;
        document.body.appendChild(modal);
        
        // Tab switching
        modal.querySelectorAll('.state-tab').forEach(tab => {
            tab.addEventListener('click', (e) => this.switchTab(e.target.dataset.tab));
        });
        
        // Enter to send
        const input = document.getElementById('chat-input');
        input.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                this.sendMessage();
            }
        });
        
        this.injectStyles();
    }

    async open() {
        this.isOpen = true;
        document.getElementById('schema-chat-modal').classList.add('active');
        document.body.style.overflow = 'hidden';
        
        // Load current pipeline state
        await this.loadPipelineState();
        await this.loadLearnings();
    }

    close() {
        this.isOpen = false;
        document.getElementById('schema-chat-modal').classList.remove('active');
        document.body.style.overflow = '';
    }

    async loadPipelineState() {
        try {
            const response = await fetch('/api/pipeline/state');
            if (response.ok) {
                this.pipelineState = await response.json();
                this.renderState('raw');
            }
        } catch (e) {
            console.log('No pipeline state yet');
        }
    }

    async loadLearnings() {
        try {
            // Load learnings for all sources
            const response = await fetch('/api/learnings/all');
            if (response.ok) {
                this.learnings = await response.json();
            }
        } catch (e) {
            this.learnings = [];
        }
    }

    switchTab(tab) {
        document.querySelectorAll('.state-tab').forEach(t => t.classList.remove('active'));
        document.querySelector(`[data-tab="${tab}"]`).classList.add('active');
        this.renderState(tab);
    }

    renderState(tab) {
        const container = document.getElementById('state-content');
        
        if (!this.pipelineState && tab !== 'learnings') {
            container.innerHTML = '<div class="state-empty">Run a pipeline step to see data here</div>';
            return;
        }
        
        switch(tab) {
            case 'raw':
                const rawData = this.pipelineState?.raw_data;
                container.innerHTML = rawData ? `
                    <div class="state-data">
                        <div class="data-label">Source: ${rawData.url || 'Unknown'}</div>
                        <pre class="data-preview">${this.escapeHtml(rawData.text?.substring(0, 1500) || 'No text')}</pre>
                    </div>
                ` : '<div class="state-empty">No raw data yet. Run "Scrape" step first.</div>';
                break;
                
            case 'schema':
                const schema = this.pipelineState?.schema;
                container.innerHTML = schema ? `
                    <div class="state-data">
                        <div class="data-label">Discovered Schema</div>
                        <pre class="data-preview">${JSON.stringify(schema, null, 2)}</pre>
                    </div>
                ` : '<div class="state-empty">No schema yet. Run "Discover" step first.</div>';
                break;
                
            case 'extracted':
                const extracted = this.pipelineState?.extracted;
                container.innerHTML = extracted ? `
                    <div class="state-data">
                        <div class="data-label">Extracted Data (${Array.isArray(extracted) ? extracted.length : 1} items)</div>
                        <pre class="data-preview">${JSON.stringify(extracted, null, 2)}</pre>
                    </div>
                ` : '<div class="state-empty">No extracted data yet. Run "Extract" step first.</div>';
                break;
                
            case 'learnings':
                container.innerHTML = this.learnings?.length ? `
                    <div class="learnings-list">
                        ${this.learnings.map(l => `
                            <div class="learning-item">
                                <div class="learning-field">${l.field_name}</div>
                                <div class="learning-rule">${l.rule_type}: ${l.rule_value}</div>
                                <div class="learning-meta">Applied ${l.times_applied || 0}x • ${Math.round((l.confidence || 0.5) * 100)}% confident</div>
                            </div>
                        `).join('')}
                    </div>
                ` : '<div class="state-empty">No learnings yet. Answer AI questions to build knowledge.</div>';
                break;
        }
    }

    sendSuggestion(text) {
        document.getElementById('chat-input').value = text;
        this.sendMessage();
    }

    async sendMessage() {
        const input = document.getElementById('chat-input');
        const message = input.value.trim();
        if (!message) return;
        
        // Add user message
        this.addMessage('user', message);
        input.value = '';
        
        // Show typing indicator
        this.setStatus('Thinking...');
        const typingId = this.addMessage('ai', '<div class="typing-indicator"><span></span><span></span><span></span></div>', true);
        
        try {
            const response = await fetch('/api/ai/schema-chat', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    message: message,
                    pipeline_state: this.pipelineState,
                    context: {
                        learnings: this.learnings
                    }
                })
            });
            
            const data = await response.json();
            
            // Remove typing indicator
            document.getElementById(typingId)?.remove();
            
            // Add AI response
            this.addMessage('ai', data.response);
            
            // If there's an action, show it
            if (data.action) {
                this.addMessage('system', `✅ Action: ${data.action.description}`);
                
                // Refresh learnings if one was created
                if (data.action.type === 'learning_created') {
                    await this.loadLearnings();
                    this.switchTab('learnings');
                }
            }
            
            this.setStatus('Ready');
            
        } catch (error) {
            document.getElementById(typingId)?.remove();
            this.addMessage('ai', 'Sorry, I had trouble processing that. Please try again.');
            this.setStatus('Error');
        }
    }

    addMessage(type, content, isTemp = false) {
        const container = document.getElementById('chat-messages');
        const id = 'msg-' + Date.now();
        
        const avatars = {
            'user': '👤',
            'ai': '🧠',
            'system': '⚙️'
        };
        
        const div = document.createElement('div');
        div.id = id;
        div.className = `chat-message chat-${type}`;
        div.innerHTML = `
            <div class="chat-avatar">${avatars[type]}</div>
            <div class="chat-bubble">${content}</div>
        `;
        
        container.appendChild(div);
        container.scrollTop = container.scrollHeight;
        
        return id;
    }

    setStatus(status) {
        document.getElementById('chat-status').textContent = status;
    }

    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    injectStyles() {
        if (document.getElementById('schema-chat-styles')) return;
        
        const style = document.createElement('style');
        style.id = 'schema-chat-styles';
        style.textContent = `
            .schema-chat-modal { display: none; position: fixed; top: 0; left: 0; right: 0; bottom: 0; z-index: 10000; }
            .schema-chat-modal.active { display: flex; align-items: center; justify-content: center; }
            .schema-chat-overlay { position: absolute; top: 0; left: 0; right: 0; bottom: 0; background: rgba(0,0,0,0.7); }
            
            .schema-chat-container { 
                position: relative; width: 95vw; max-width: 1400px; height: 85vh; 
                background: white; border-radius: 16px; display: flex; flex-direction: column;
                box-shadow: 0 25px 50px rgba(0,0,0,0.3);
            }
            
            .schema-chat-header {
                display: flex; align-items: center; padding: 16px 24px;
                background: linear-gradient(135deg, #7c3aed 0%, #6366f1 100%);
                border-radius: 16px 16px 0 0; color: white;
            }
            .schema-chat-title { display: flex; align-items: center; gap: 12px; flex: 1; }
            .schema-chat-title h2 { margin: 0; font-size: 20px; }
            .schema-chat-icon { font-size: 28px; }
            .schema-chat-status { padding: 4px 12px; background: rgba(255,255,255,0.2); border-radius: 12px; font-size: 12px; }
            .schema-chat-close { background: rgba(255,255,255,0.2); border: none; color: white; width: 32px; height: 32px; border-radius: 50%; cursor: pointer; font-size: 20px; margin-left: 16px; }
            
            .schema-chat-body { display: grid; grid-template-columns: 1fr 1fr; flex: 1; overflow: hidden; }
            
            .schema-chat-state { border-right: 1px solid #e5e7eb; display: flex; flex-direction: column; }
            .schema-chat-state h3 { margin: 0; padding: 16px; background: #f9fafb; border-bottom: 1px solid #e5e7eb; font-size: 14px; }
            .state-tabs { display: flex; border-bottom: 1px solid #e5e7eb; background: #f9fafb; }
            .state-tab { flex: 1; padding: 10px; border: none; background: none; cursor: pointer; font-size: 12px; font-weight: 600; color: #6b7280; }
            .state-tab.active { background: white; color: #7c3aed; border-bottom: 2px solid #7c3aed; }
            .state-content { flex: 1; overflow: auto; padding: 16px; }
            .state-empty { color: #9ca3af; text-align: center; padding: 40px; }
            .state-data { font-size: 13px; }
            .data-label { font-weight: 600; color: #374151; margin-bottom: 8px; }
            .data-preview { background: #1e1e1e; color: #d4d4d4; padding: 16px; border-radius: 8px; font-size: 11px; white-space: pre-wrap; max-height: 400px; overflow: auto; }
            
            .learnings-list { display: flex; flex-direction: column; gap: 12px; }
            .learning-item { padding: 12px; background: #f3f4f6; border-radius: 8px; border-left: 4px solid #7c3aed; }
            .learning-field { font-weight: 600; color: #111827; }
            .learning-rule { font-size: 13px; color: #4b5563; margin-top: 4px; }
            .learning-meta { font-size: 11px; color: #9ca3af; margin-top: 4px; }
            
            .schema-chat-conversation { display: flex; flex-direction: column; }
            .chat-messages { flex: 1; overflow-y: auto; padding: 16px; display: flex; flex-direction: column; gap: 16px; }
            
            .chat-message { display: flex; gap: 12px; }
            .chat-message.chat-user { flex-direction: row-reverse; }
            .chat-message.chat-system { justify-content: center; }
            .chat-avatar { width: 36px; height: 36px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 20px; background: #f3f4f6; flex-shrink: 0; }
            .chat-user .chat-avatar { background: #ddd6fe; }
            .chat-bubble { max-width: 80%; padding: 12px 16px; border-radius: 16px; background: #f3f4f6; }
            .chat-user .chat-bubble { background: #7c3aed; color: white; border-radius: 16px 16px 4px 16px; }
            .chat-ai .chat-bubble { border-radius: 16px 16px 16px 4px; }
            .chat-system .chat-bubble { background: #d1fae5; color: #065f46; font-size: 13px; }
            .chat-bubble ul { margin: 8px 0; padding-left: 20px; }
            .chat-bubble li { margin: 4px 0; }
            
            .chat-input-area { border-top: 1px solid #e5e7eb; padding: 16px; }
            .chat-suggestions { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 12px; }
            .chat-suggestions button { padding: 6px 12px; background: #f3f4f6; border: 1px solid #e5e7eb; border-radius: 16px; font-size: 12px; cursor: pointer; }
            .chat-suggestions button:hover { background: #e5e7eb; }
            .chat-input-wrapper { display: flex; gap: 8px; }
            #chat-input { flex: 1; padding: 12px; border: 1px solid #e5e7eb; border-radius: 12px; resize: none; font-size: 14px; }
            #chat-send { padding: 12px 24px; background: #7c3aed; color: white; border: none; border-radius: 12px; cursor: pointer; font-weight: 600; }
            #chat-send:hover { background: #6d28d9; }
            
            .typing-indicator { display: flex; gap: 4px; padding: 8px 0; }
            .typing-indicator span { width: 8px; height: 8px; background: #9ca3af; border-radius: 50%; animation: typing 1.4s infinite; }
            .typing-indicator span:nth-child(2) { animation-delay: 0.2s; }
            .typing-indicator span:nth-child(3) { animation-delay: 0.4s; }
            @keyframes typing { 0%, 60%, 100% { transform: translateY(0); } 30% { transform: translateY(-4px); } }
        `;
        document.head.appendChild(style);
    }
}

// Initialize and expose globally
window.schemaChat = new SchemaChat();
window.openSchemaChat = () => schemaChat.open();

console.log('✅ Schema Chat loaded');
