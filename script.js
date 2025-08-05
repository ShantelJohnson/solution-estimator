// AWS Solution Estimator - Updated for Two-Agent Architecture
class SolutionEstimator {
    constructor() {
        this.chatMessages = document.getElementById('chatMessages');
        this.userInput = document.getElementById('userInput');
        this.sendButton = document.getElementById('sendButton');
        this.estimatePanel = document.getElementById('estimatePanel');
        this.estimateContent = document.getElementById('estimateContent');
        this.newEstimateButton = document.getElementById('newEstimateButton');
        this.exportButton = document.getElementById('exportButton');
        
        // API endpoint - updated for current deployment
        this.apiEndpoint = this.getApiEndpoint();
        
        this.conversationState = {
            messages: [],
            currentEstimate: null
        };
        
        this.initializeEventListeners();
        this.addWelcomeMessage();
    }
    
    getApiEndpoint() {
        // Use the current API Gateway endpoint
        return 'https://ie060ve7d2.execute-api.us-east-1.amazonaws.com/prod';
    }
    
    initializeEventListeners() {
        this.sendButton.addEventListener('click', () => this.sendMessage());
        this.userInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                this.sendMessage();
            }
        });
        
        this.newEstimateButton.addEventListener('click', () => this.startNewEstimate());
        this.exportButton.addEventListener('click', () => this.exportEstimate());
    }
    
    addWelcomeMessage() {
        const welcomeMessage = `👋 **Welcome to AWS Solution Estimator!**

I'm your AI-powered AWS pricing assistant. I can help you estimate costs for various AWS solutions and provide architectural guidance.

**What I can help with:**
• Web applications and APIs
• Data analytics and streaming pipelines  
• AI and machine learning solutions
• Mobile app backends
• And much more!

Just describe what you want to build, and I'll provide detailed cost estimates and recommendations.

**Try saying:** "Hi!" or "I need a web app for my startup"`;

        this.addMessage(welcomeMessage, 'bot');
    }
    
    async sendMessage() {
        const message = this.userInput.value.trim();
        if (!message) return;
        
        // Add user message to chat
        this.addMessage(message, 'user');
        this.conversationState.messages.push({role: 'user', content: message});
        this.userInput.value = '';
        this.sendButton.disabled = true;
        
        // Show typing indicator
        this.showTypingIndicator();
        
        try {
            // Call the backend API
            const response = await this.callEstimatorAPI(message);
            this.hideTypingIndicator();
            
            if (response.error) {
                this.addMessage(`I apologize, but I encountered an error: ${response.error}. Please try rephrasing your question.`, 'bot');
            } else {
                // Handle the response from the two-agent API
                this.handleTwoAgentResponse(response);
            }
        } catch (error) {
            this.hideTypingIndicator();
            console.error('API call failed:', error);
            this.addMessage('I apologize, but I\'m having trouble connecting to the pricing service. Please try again in a moment.', 'bot');
        }
        
        this.sendButton.disabled = false;
    }
    
    async callEstimatorAPI(message) {
        try {
            const response = await fetch(`${this.apiEndpoint}/estimate`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    message: message  // Simplified - only send the message
                })
            });
            
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}: ${response.statusText}`);
            }
            
            return await response.json();
        } catch (error) {
            console.error('API call error:', error);
            throw error;
        }
    }
    
    handleTwoAgentResponse(response) {
        // Handle the new two-agent response format
        console.log('Two-agent response:', response);
        
        if (response.response && response.intent) {
            // Add the response to chat
            this.addMessage(response.response, 'bot');
            this.conversationState.messages.push({role: 'assistant', content: response.response});
            
            // Handle different intents
            switch (response.intent) {
                case 'greeting':
                    this.showGreetingSuggestions();
                    break;
                case 'vague_request':
                    this.showClarificationSuggestions();
                    break;
                case 'specific_request':
                    // Check if the response contains pricing information
                    if (this.containsPricingInfo(response.response)) {
                        this.extractAndDisplayPricing(response.response);
                        this.showFollowUpSuggestions();
                    }
                    break;
                case 'general_question':
                    this.showExampleSuggestions();
                    break;
                default:
                    this.showGeneralSuggestions();
            }
        } else {
            // Fallback for unexpected response format
            this.addMessage('I received your request but encountered an unexpected response format. Please try rephrasing your question.', 'bot');
        }
    }
    
    containsPricingInfo(responseText) {
        // Check if the response contains pricing information
        const pricingIndicators = [
            'monthly cost', 'estimated cost', '$', 'pricing', 'cost breakdown',
            'per month', 'cost range', 'estimated monthly'
        ];
        const lowerResponse = responseText.toLowerCase();
        return pricingIndicators.some(indicator => lowerResponse.includes(indicator));
    }
    
    extractAndDisplayPricing(responseText) {
        // Extract pricing information from the response text
        const costMatches = responseText.match(/\$(\d+)(?:\s*(?:to|-)\s*\$(\d+))?/g);
        
        if (costMatches && costMatches.length > 0) {
            // Try to extract the main cost range
            const mainCostMatch = responseText.match(/\$(\d+)\s*(?:to|-)\s*\$(\d+)/);
            
            if (mainCostMatch) {
                const lowCost = parseInt(mainCostMatch[1]);
                const highCost = parseInt(mainCostMatch[2]);
                
                // Create a simplified estimate object
                const estimate = {
                    solution_type: this.extractSolutionType(responseText),
                    monthly_low: lowCost,
                    monthly_high: highCost,
                    services: this.extractServices(responseText),
                    full_response: responseText
                };
                
                this.displayEstimate(estimate);
            }
        }
    }
    
    extractSolutionType(responseText) {
        // Try to extract solution type from the response
        const lines = responseText.split('\n');
        for (const line of lines) {
            if (line.includes('Solution Overview') || line.includes('solution')) {
                const nextLine = lines[lines.indexOf(line) + 1];
                if (nextLine && nextLine.trim()) {
                    return nextLine.trim().replace(/^[-•*]\s*/, '');
                }
            }
        }
        return 'AWS Solution';
    }
    
    extractServices(responseText) {
        // Extract service information from the response
        const services = {};
        const lines = responseText.split('\n');
        
        for (const line of lines) {
            // Look for service cost patterns like "Amazon EC2: $10 - $50 per month"
            const serviceMatch = line.match(/(Amazon\s+\w+|AWS\s+\w+|[\w\s]+):\s*\$(\d+)\s*(?:to|-)\s*\$(\d+)/i);
            if (serviceMatch) {
                const serviceName = serviceMatch[1].trim();
                const lowCost = parseInt(serviceMatch[2]);
                const highCost = parseInt(serviceMatch[3]);
                
                services[serviceName] = {
                    low: lowCost,
                    high: highCost,
                    unit: 'monthly',
                    source: 'extracted'
                };
            }
        }
        
        return services;
    }
    
    displayEstimate(estimate) {
        this.conversationState.currentEstimate = estimate;
        
        const { solution_type, monthly_low, monthly_high, services } = estimate;
        
        let html = `
            <div class="estimate-header">
                <h3>${solution_type}</h3>
                <div class="cost-range">
                    <span class="cost-label">Estimated Monthly Cost</span>
                    <span class="cost-value">$${monthly_low} - $${monthly_high}</span>
                </div>
            </div>
        `;
        
        if (Object.keys(services).length > 0) {
            html += `
                <div class="services-breakdown">
                    <h4>Service Breakdown</h4>
                    <div class="services-list">
            `;
            
            for (const [service, pricing] of Object.entries(services)) {
                html += `
                    <div class="service-item">
                        <span class="service-name">${service}</span>
                        <span class="service-cost">$${pricing.low} - $${pricing.high}/month</span>
                    </div>
                `;
            }
            
            html += `
                    </div>
                </div>
            `;
        }
        
        html += `
            <div class="estimate-footer">
                <small>💡 This is a rough estimate based on typical usage patterns. Actual costs may vary.</small>
            </div>
        `;
        
        this.estimateContent.innerHTML = html;
        this.estimatePanel.style.display = 'block';
    }
    
    showGreetingSuggestions() {
        this.showSuggestions([
            "I want to build a web application",
            "I need help with data analytics",
            "I'm looking for AI/ML solutions",
            "What can you help me with?"
        ]);
    }
    
    showClarificationSuggestions() {
        this.showSuggestions([
            "I need a web app for 1000 users with a database",
            "I want real-time analytics for streaming data",
            "I need a chatbot for customer service",
            "I'm building a mobile app backend"
        ]);
    }
    
    showExampleSuggestions() {
        this.showSuggestions([
            "Estimate costs for an e-commerce website",
            "I need a data pipeline with OpenSearch",
            "Help me price a serverless API",
            "What would a machine learning solution cost?"
        ]);
    }
    
    showFollowUpSuggestions() {
        this.showSuggestions([
            "How can I optimize these costs?",
            "What about high availability options?",
            "Can you suggest alternatives?",
            "What are the main cost drivers?"
        ]);
    }
    
    showGeneralSuggestions() {
        this.showSuggestions([
            "I need pricing for a web application",
            "Help me with AWS cost estimation",
            "What services do I need for my project?",
            "Can you explain AWS pricing?"
        ]);
    }
    
    showSuggestions(suggestions) {
        // Remove existing suggestions
        const existingSuggestions = document.querySelector('.suggestions');
        if (existingSuggestions) {
            existingSuggestions.remove();
        }
        
        // Create new suggestions
        const suggestionsDiv = document.createElement('div');
        suggestionsDiv.className = 'suggestions';
        suggestionsDiv.innerHTML = `
            <div class="suggestions-header">💡 Try asking:</div>
            <div class="suggestions-list">
                ${suggestions.map(suggestion => 
                    `<button class="suggestion-btn" onclick="estimator.sendSuggestion('${suggestion}')">${suggestion}</button>`
                ).join('')}
            </div>
        `;
        
        this.chatMessages.appendChild(suggestionsDiv);
        this.scrollToBottom();
    }
    
    sendSuggestion(suggestion) {
        this.userInput.value = suggestion;
        this.sendMessage();
    }
    
    addMessage(content, sender) {
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${sender}-message`;
        
        // Convert markdown-like formatting to HTML
        const formattedContent = this.formatMessage(content);
        
        messageDiv.innerHTML = `
            <div class="message-content">${formattedContent}</div>
            <div class="message-time">${new Date().toLocaleTimeString()}</div>
        `;
        
        this.chatMessages.appendChild(messageDiv);
        this.scrollToBottom();
    }
    
    formatMessage(content) {
        // Convert basic markdown to HTML
        return content
            .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
            .replace(/\*(.*?)\*/g, '<em>$1</em>')
            .replace(/\n/g, '<br>')
            .replace(/•/g, '&bull;');
    }
    
    showTypingIndicator() {
        const typingDiv = document.createElement('div');
        typingDiv.className = 'message bot-message typing-indicator';
        typingDiv.innerHTML = `
            <div class="message-content">
                <div class="typing-dots">
                    <span></span>
                    <span></span>
                    <span></span>
                </div>
            </div>
        `;
        
        this.chatMessages.appendChild(typingDiv);
        this.scrollToBottom();
    }
    
    hideTypingIndicator() {
        const typingIndicator = document.querySelector('.typing-indicator');
        if (typingIndicator) {
            typingIndicator.remove();
        }
    }
    
    scrollToBottom() {
        this.chatMessages.scrollTop = this.chatMessages.scrollHeight;
    }
    
    startNewEstimate() {
        this.conversationState = {
            messages: [],
            currentEstimate: null
        };
        
        this.chatMessages.innerHTML = '';
        this.estimatePanel.style.display = 'none';
        this.addWelcomeMessage();
    }
    
    exportEstimate() {
        if (!this.conversationState.currentEstimate) {
            alert('No estimate to export. Please generate an estimate first.');
            return;
        }
        
        const estimate = this.conversationState.currentEstimate;
        const exportData = {
            solution_type: estimate.solution_type,
            monthly_cost_range: `$${estimate.monthly_low} - $${estimate.monthly_high}`,
            services: estimate.services,
            conversation: this.conversationState.messages,
            generated_at: new Date().toISOString()
        };
        
        const blob = new Blob([JSON.stringify(exportData, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `aws-estimate-${Date.now()}.json`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
    }
}

// Initialize the estimator when the page loads
let estimator;
document.addEventListener('DOMContentLoaded', () => {
    estimator = new SolutionEstimator();
});
