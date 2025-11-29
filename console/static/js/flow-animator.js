/**
 * Flow Animator - Visualize Data Flowing Through Pipeline
 * Creates animated particles that move between pipeline stages
 */

class FlowAnimator {
    constructor() {
        this.activeAnimations = [];
        this.stagePositions = {};
        this.initialized = false;
    }

    /**
     * Initialize the animator by calculating stage positions
     * Re-calculates on each animation call to handle scroll/resize
     */
    init() {
        // Calculate positions of each stage for animation
        const stages = ['scrape', 'discover', 'extract', 'normalize', 'store'];
        
        stages.forEach(stageName => {
            const stageEl = document.getElementById(`step-${stageName}`);
            if (stageEl) {
                const rect = stageEl.getBoundingClientRect();
                // Account for scroll position
                this.stagePositions[stageName] = {
                    x: rect.left + rect.width / 2 + window.scrollX,
                    y: rect.top + rect.height / 2 + window.scrollY,
                    element: stageEl
                };
            }
        });
        
        this.initialized = Object.keys(this.stagePositions).length > 0;
        if (!this.initialized) {
            console.warn('⚠️ Flow animator: No stages found');
        }
    }
    
    /**
     * Run a demo animation to test the system
     */
    demo() {
        console.log('🎬 Running flow animation demo');
        this.init();
        
        const stages = ['scrape', 'discover', 'extract', 'normalize', 'store'];
        let delay = 0;
        
        for (let i = 0; i < stages.length - 1; i++) {
            setTimeout(() => {
                this.animateFlow(stages[i], stages[i + 1], 5000);
            }, delay);
            delay += 800;
        }
    }

    /**
     * Animate data flowing from one stage to another
     * @param {string} fromStage - Source stage name
     * @param {string} toStage - Target stage name
     * @param {number} dataSize - Size of data (affects particle count)
     */
    animateFlow(fromStage, toStage, dataSize = 1000) {
        this.init(); // Ensure initialized
        
        const from = this.stagePositions[fromStage];
        const to = this.stagePositions[toStage];
        
        if (!from || !to) {
            console.warn(`Cannot animate flow: ${fromStage} → ${toStage}`);
            return;
        }
        
        // Calculate number of particles based on data size
        // 1 particle per 10KB, min 3, max 20
        const particleCount = Math.max(3, Math.min(20, Math.ceil(dataSize / 10000)));
        
        console.log(`Animating ${particleCount} particles: ${fromStage} → ${toStage}`);
        
        // Create particles with staggered delays
        for (let i = 0; i < particleCount; i++) {
            setTimeout(() => {
                this.createParticle(from, to, i);
            }, i * 150); // Stagger by 150ms
        }
    }

    /**
     * Create a single animated particle
     */
    createParticle(from, to, index) {
        const particle = document.createElement('div');
        particle.className = 'flow-particle';
        
        // Random color variation
        const colors = ['#3B82F6', '#10B981', '#F59E0B', '#EF4444', '#8B5CF6'];
        const color = colors[index % colors.length];
        particle.style.backgroundColor = color;
        particle.style.boxShadow = `0 0 10px ${color}`;
        
        // Set initial position
        particle.style.left = `${from.x}px`;
        particle.style.top = `${from.y}px`;
        
        // Add to body
        document.body.appendChild(particle);
        
        // Calculate animation path
        const deltaX = to.x - from.x;
        const deltaY = to.y - from.y;
        const duration = 1000; // 1 second
        
        // Animate using CSS transform
        particle.style.transform = `translate(${deltaX}px, ${deltaY}px)`;
        particle.style.transition = `transform ${duration}ms ease-in-out, opacity ${duration}ms`;
        
        // Fade out near end
        setTimeout(() => {
            particle.style.opacity = '0';
        }, duration - 200);
        
        // Remove after animation
        setTimeout(() => {
            if (particle.parentNode) {
                particle.parentNode.removeChild(particle);
            }
        }, duration + 100);
        
        // Track active animation
        this.activeAnimations.push({
            particle,
            from: from,
            to: to,
            createdAt: Date.now()
        });
    }

    /**
     * Clear all active animations
     */
    clearAll() {
        this.activeAnimations.forEach(anim => {
            if (anim.particle.parentNode) {
                anim.particle.parentNode.removeChild(anim.particle);
            }
        });
        this.activeAnimations = [];
    }

    /**
     * Get next stage in pipeline
     */
    getNextStage(currentStage) {
        const stages = ['scrape', 'discover', 'extract', 'normalize', 'store'];
        const currentIndex = stages.indexOf(currentStage);
        return currentIndex >= 0 && currentIndex < stages.length - 1 ? 
            stages[currentIndex + 1] : null;
    }
}

// Create global instance
window.flowAnimator = new FlowAnimator();

/**
 * Helper function called by socket-handler.js
 */
function animateDataFlow(fromStage, toStage, dataSize) {
    if (window.flowAnimator) {
        window.flowAnimator.animateFlow(fromStage, toStage, dataSize);
    }
}

// Make available globally
window.animateDataFlow = animateDataFlow;

console.log('✅ Flow animator loaded');
