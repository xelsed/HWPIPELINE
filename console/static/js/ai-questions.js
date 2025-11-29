/**
 * AI Questions - Handles proactive AI questions UI
 * Part of Phase 12: Proactive AI Schema Learning
 */

class AIQuestionManager {
    constructor() {
        this.questions = [];
        this.currentIndex = 0;
        this.modalOpen = false;
        this.init();
    }

    async init() {
        // Create UI elements
        this.createBadge();
        this.createModal();
        
        // Load pending questions
        await this.loadPendingQuestions();
        
        // Poll for new questions every 30 seconds
        setInterval(() => this.checkForNewQuestions(), 30000);
        
        // Listen for Socket.IO events
        if (typeof socket !== 'undefined') {
            socket.on('new_question', (data) => this.onNewQuestion(data));
            socket.on('question_answered', (data) => this.onQuestionAnswered(data));
        }
        
        console.log('✅ AI Question Manager initialized');
    }

    createBadge() {
        // Create notification badge
        const badge = document.createElement('div');
        badge.id = 'ai-question-badge';
        badge.className = 'ai-question-badge';
        badge.innerHTML = `
            <button onclick="aiQuestions.openModal()" class="ai-badge-btn">
                <span class="ai-badge-icon">🧠</span>
                <span class="ai-badge-count" id="question-count">0</span>
            </button>
        `;
        badge.style.display = 'none';
        document.body.appendChild(badge);
    }

    createModal() {
        const modal = document.createElement('div');
        modal.id = 'ai-question-modal';
        modal.className = 'ai-modal';
        modal.innerHTML = `
            <div class="ai-modal-overlay" onclick="aiQuestions.closeModal()"></div>
            <div class="ai-modal-content">
                <div class="ai-modal-header">
                    <h2>🧠 AI Needs Your Help</h2>
                    <span class="ai-modal-progress" id="question-progress">1 of 1</span>
                    <button class="ai-modal-close" onclick="aiQuestions.closeModal()">×</button>
                </div>
                <div class="ai-modal-body" id="question-body">
                    <!-- Question content will be inserted here -->
                </div>
                <div class="ai-modal-footer">
                    <button class="ai-btn ai-btn-skip" onclick="aiQuestions.skipQuestion()">Skip</button>
                    <div class="ai-nav-buttons">
                        <button class="ai-btn ai-btn-prev" onclick="aiQuestions.prevQuestion()" id="prev-btn">← Prev</button>
                        <button class="ai-btn ai-btn-next" onclick="aiQuestions.nextQuestion()" id="next-btn">Next →</button>
                    </div>
                </div>
            </div>
        `;
        document.body.appendChild(modal);
    }

    async loadPendingQuestions() {
        try {
            const response = await fetch('/api/questions/pending');
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}`);
            }
            this.questions = await response.json();
            this.updateBadge();
            
            if (this.questions.length > 0) {
                this.showNotification();
            }
        } catch (error) {
            console.error('Failed to load questions:', error);
            this.showError('Could not load AI questions. Check connection.');
        }
    }
    
    showError(message) {
        const toast = document.createElement('div');
        toast.className = 'ai-toast ai-toast-error';
        toast.innerHTML = `
            <div class="ai-toast-content" style="border-left-color: #ef4444;">
                <span class="ai-toast-icon">⚠️</span>
                <span class="ai-toast-text">${message}</span>
                <button class="ai-toast-close" onclick="this.parentElement.parentElement.remove();">×</button>
            </div>
        `;
        document.body.appendChild(toast);
        setTimeout(() => toast.remove(), 5000);
    }

    async checkForNewQuestions() {
        try {
            const response = await fetch('/api/questions/count');
            const data = await response.json();
            
            if (data.pending > this.questions.length) {
                await this.loadPendingQuestions();
            }
        } catch (error) {
            console.error('Failed to check questions:', error);
        }
    }

    updateBadge() {
        const badge = document.getElementById('ai-question-badge');
        const count = document.getElementById('question-count');
        
        if (this.questions.length > 0) {
            badge.style.display = 'block';
            count.textContent = this.questions.length;
        } else {
            badge.style.display = 'none';
        }
    }

    showNotification() {
        // Show a toast notification
        const toast = document.createElement('div');
        toast.className = 'ai-toast';
        toast.innerHTML = `
            <div class="ai-toast-content">
                <span class="ai-toast-icon">🧠</span>
                <span class="ai-toast-text">AI has ${this.questions.length} question${this.questions.length > 1 ? 's' : ''} about your data</span>
                <button class="ai-toast-btn" onclick="aiQuestions.openModal(); this.parentElement.parentElement.remove();">Answer Now</button>
                <button class="ai-toast-close" onclick="this.parentElement.parentElement.remove();">×</button>
            </div>
        `;
        document.body.appendChild(toast);
        
        // Auto-dismiss after 10 seconds
        setTimeout(() => toast.remove(), 10000);
    }

    openModal() {
        if (this.questions.length === 0) {
            alert('No pending questions!');
            return;
        }
        
        this.modalOpen = true;
        this.currentIndex = 0;
        document.getElementById('ai-question-modal').classList.add('active');
        this.renderCurrentQuestion();
    }

    closeModal() {
        this.modalOpen = false;
        document.getElementById('ai-question-modal').classList.remove('active');
    }

    renderCurrentQuestion() {
        const question = this.questions[this.currentIndex];
        if (!question) return;
        
        const body = document.getElementById('question-body');
        const progress = document.getElementById('question-progress');
        const context = JSON.parse(question.context || '{}');
        const options = JSON.parse(question.options || '[]');
        
        progress.textContent = `${this.currentIndex + 1} of ${this.questions.length}`;
        
        body.innerHTML = `
            <div class="ai-question">
                <div class="ai-question-source">
                    Source: <strong>${question.source_name}</strong> (${question.source_type})
                </div>
                <div class="ai-question-text">
                    ${question.question_text}
                </div>
                ${this.renderContext(context)}
                <div class="ai-question-options">
                    ${options.map((opt, i) => `
                        <label class="ai-option">
                            <input type="radio" name="answer" value="${opt}" 
                                   onchange="aiQuestions.selectAnswer('${opt.replace(/'/g, "\\'")}')">
                            <span class="ai-option-text">${opt}</span>
                        </label>
                    `).join('')}
                </div>
                <button class="ai-btn ai-btn-submit" id="submit-btn" disabled
                        onclick="aiQuestions.submitAnswer()">
                    Submit Answer
                </button>
            </div>
        `;
        
        // Update nav buttons
        document.getElementById('prev-btn').disabled = this.currentIndex === 0;
        document.getElementById('next-btn').disabled = this.currentIndex >= this.questions.length - 1;
    }

    renderContext(context) {
        let html = '<div class="ai-question-context">';
        
        if (context.found_formats) {
            html += '<div class="context-section"><strong>Found formats:</strong><ul>';
            context.found_formats.forEach(f => {
                html += `<li><code>${f.name}</code>: "${f.examples?.[0] || ''}"</li>`;
            });
            html += '</ul></div>';
        }
        
        if (context.candidates) {
            html += '<div class="context-section"><strong>Candidates:</strong><ul>';
            context.candidates.forEach(c => {
                html += `<li>"${c}"</li>`;
            });
            html += '</ul></div>';
        }
        
        if (context.examples) {
            html += '<div class="context-section"><strong>Examples from page:</strong><ul>';
            context.examples.slice(0, 5).forEach(e => {
                html += `<li><code>${e}</code></li>`;
            });
            html += '</ul></div>';
        }
        
        if (context.raw_excerpt) {
            html += `<div class="context-section">
                <strong>Raw data excerpt:</strong>
                <pre class="context-raw">${context.raw_excerpt.substring(0, 300)}...</pre>
            </div>`;
        }
        
        html += '</div>';
        return html;
    }

    selectAnswer(answer) {
        this.selectedAnswer = answer;
        document.getElementById('submit-btn').disabled = false;
    }

    async submitAnswer() {
        const question = this.questions[this.currentIndex];
        if (!question || !this.selectedAnswer) return;
        
        const submitBtn = document.getElementById('submit-btn');
        submitBtn.textContent = 'Submitting...';
        submitBtn.disabled = true;
        
        try {
            const response = await fetch(`/api/questions/${question.id}/answer`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ answer: this.selectedAnswer })
            });
            
            if (!response.ok) {
                const errorData = await response.json();
                throw new Error(errorData.error || `HTTP ${response.status}`);
            }
            
            // Remove answered question
            this.questions.splice(this.currentIndex, 1);
            this.updateBadge();
            
            // Show success
            this.showAnswerSuccess();
            
            // Move to next or close
            if (this.questions.length === 0) {
                setTimeout(() => this.closeModal(), 1500);
            } else {
                if (this.currentIndex >= this.questions.length) {
                    this.currentIndex = this.questions.length - 1;
                }
                setTimeout(() => this.renderCurrentQuestion(), 1500);
            }
        } catch (error) {
            console.error('Failed to submit answer:', error);
            this.showError(`Failed to submit: ${error.message}`);
            submitBtn.textContent = 'Submit Answer';
            submitBtn.disabled = false;
        }
    }

    showAnswerSuccess() {
        const body = document.getElementById('question-body');
        body.innerHTML = `
            <div class="ai-success">
                <div class="ai-success-icon">✓</div>
                <div class="ai-success-text">Thanks! AI learned from your answer.</div>
                <div class="ai-success-subtext">
                    ${this.questions.length > 0 ? `${this.questions.length} more question${this.questions.length > 1 ? 's' : ''} remaining` : 'All questions answered!'}
                </div>
            </div>
        `;
    }

    skipQuestion() {
        if (this.currentIndex < this.questions.length - 1) {
            this.currentIndex++;
        } else if (this.currentIndex > 0) {
            this.currentIndex = 0;
        }
        this.renderCurrentQuestion();
    }

    prevQuestion() {
        if (this.currentIndex > 0) {
            this.currentIndex--;
            this.renderCurrentQuestion();
        }
    }

    nextQuestion() {
        if (this.currentIndex < this.questions.length - 1) {
            this.currentIndex++;
            this.renderCurrentQuestion();
        }
    }

    onNewQuestion(data) {
        console.log('New question received:', data);
        this.loadPendingQuestions();
    }

    onQuestionAnswered(data) {
        console.log('Question answered:', data);
    }
}

// Initialize global instance
window.aiQuestions = new AIQuestionManager();
