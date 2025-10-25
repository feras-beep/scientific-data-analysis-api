/**
 * Claude AI Integration for Scientific Data Analysis
 * Provides intelligent conversation and guidance
 */

class ClaudeAssistant {
    constructor(apiKey) {
        this.apiKey = apiKey;
        this.conversationHistory = [];
        this.cache = new Map();
        this.totalCost = 0;
        this.callCount = 0;

        // Cost tracking
        this.inputCostPer1M = 3.00;  // $3 per million tokens
        this.outputCostPer1M = 15.00; // $15 per million tokens

        // Load cost data from localStorage
        this.loadCostData();
    }

    /**
     * Ask Claude a question with context
     */
    async ask(message, context = {}) {
        // Check cache first
        const cacheKey = this.getCacheKey(message, context);
        if (this.cache.has(cacheKey)) {
            console.log('💰 Using cached response (FREE)');
            return this.cache.get(cacheKey);
        }

        // Build system prompt with current context
        const systemPrompt = this.buildSystemPrompt(context);

        try {
            const response = await fetch('https://api.anthropic.com/v1/messages', {
                method: 'POST',
                headers: {
                    'x-api-key': this.apiKey,
                    'anthropic-version': '2023-06-01',
                    'content-type': 'application/json'
                },
                body: JSON.stringify({
                    model: 'claude-3-5-sonnet-20241022',
                    max_tokens: 1024,
                    system: systemPrompt,
                    messages: [
                        ...this.conversationHistory,
                        { role: 'user', content: message }
                    ]
                })
            });

            if (!response.ok) {
                const error = await response.json();
                throw new Error(error.error?.message || 'Claude API request failed');
            }

            const data = await response.json();
            const answer = data.content[0].text;

            // Track costs
            this.trackCost(data.usage);

            // Update conversation history (keep last 10 messages to save tokens)
            this.conversationHistory.push(
                { role: 'user', content: message },
                { role: 'assistant', content: answer }
            );

            if (this.conversationHistory.length > 20) {
                this.conversationHistory = this.conversationHistory.slice(-20);
            }

            // Cache the response
            this.cache.set(cacheKey, answer);

            return answer;

        } catch (error) {
            console.error('Claude API Error:', error);
            throw error;
        }
    }

    /**
     * Build context-aware system prompt
     */
    buildSystemPrompt(context) {
        let prompt = `You are an expert statistical analysis assistant helping researchers analyze scientific data.

Your role:
- Suggest appropriate statistical tests based on research design and data types
- Explain statistical concepts clearly
- Help interpret results (p-values, effect sizes, confidence intervals)
- Check assumptions and provide warnings
- Guide users through reproducible analysis workflows

Available analyses in the system:
- Descriptive statistics (mean, median, SD, etc.)
- Independent t-test / Mann-Whitney U (comparing two groups)
- Chi-square / Fisher's exact (categorical associations)
- Correlation and regression (coming soon)

Guidelines:
- Be concise and actionable
- Use clear, non-jargony language when possible
- Always consider reproducibility
- Recommend checking assumptions
- Suggest effect sizes alongside p-values
- Ask clarifying questions if needed

`;

        // Add current context
        if (context.project) {
            prompt += `\nCurrent Project:
- Title: ${context.project.title}
- Research Question: ${context.project.research_question}
- Study Design: ${context.project.study_design || 'Not specified'}
`;

            if (context.project.variables) {
                const vars = context.project.variables;
                prompt += `- Primary Outcome: ${vars.primary_outcome || 'Not specified'}
- Independent Variable: ${vars.independent_variable || 'Not specified'}
`;
            }
        }

        if (context.dataset) {
            prompt += `\nCurrent Dataset:
- Filename: ${context.dataset.filename}
- Rows: ${context.dataset.n_rows}
- Columns: ${context.dataset.n_columns}
`;

            if (context.dataset.inferred_types) {
                const types = Object.entries(context.dataset.inferred_types).slice(0, 10);
                prompt += `- Column Types: ${types.map(([col, type]) => `${col} (${type})`).join(', ')}
`;
            }
        }

        if (context.lastAnalysis) {
            prompt += `\nLast Analysis:
- Type: ${context.lastAnalysis.analysis_type}
- Summary: ${context.lastAnalysis.summary}
`;
        }

        return prompt;
    }

    /**
     * Determine if we should use Claude or handle locally
     */
    shouldUseClaude(message) {
        const lowerMessage = message.toLowerCase();

        // Simple commands - handle locally (FREE)
        const localCommands = [
            'create project',
            'new project',
            'upload',
            'run analysis',
            'run test',
            'download',
            'export',
            'copy code'
        ];

        if (localCommands.some(cmd => lowerMessage.includes(cmd))) {
            return false;
        }

        // Use Claude for complex questions
        const claudeKeywords = [
            'why', 'how', 'explain', 'what is', 'what does',
            'interpret', 'meaning', 'understand', 'help me',
            'should i', 'which test', 'difference between',
            'assumption', 'when to use', 'appropriate'
        ];

        return claudeKeywords.some(keyword => lowerMessage.includes(keyword));
    }

    /**
     * Get cache key for a message
     */
    getCacheKey(message, context) {
        // Simple cache based on message + basic context
        const contextKey = context.project?.project_id || 'no-project';
        return `${contextKey}:${message.toLowerCase().trim()}`;
    }

    /**
     * Track API costs
     */
    trackCost(usage) {
        const inputCost = (usage.input_tokens / 1000000) * this.inputCostPer1M;
        const outputCost = (usage.output_tokens / 1000000) * this.outputCostPer1M;
        const totalCost = inputCost + outputCost;

        this.totalCost += totalCost;
        this.callCount++;

        // Save to localStorage
        this.saveCostData();

        console.log(`💰 API Call Cost: $${totalCost.toFixed(4)} (Input: ${usage.input_tokens}, Output: ${usage.output_tokens})`);
        console.log(`📊 Total Spent: $${this.totalCost.toFixed(4)} across ${this.callCount} calls`);
    }

    /**
     * Get cost statistics
     */
    getCostStats() {
        return {
            totalCost: this.totalCost,
            callCount: this.callCount,
            averageCostPerCall: this.callCount > 0 ? this.totalCost / this.callCount : 0,
            cacheHits: this.cache.size
        };
    }

    /**
     * Save cost data to localStorage
     */
    saveCostData() {
        const data = {
            totalCost: this.totalCost,
            callCount: this.callCount,
            lastUpdated: new Date().toISOString()
        };
        localStorage.setItem('claude_cost_data', JSON.stringify(data));
    }

    /**
     * Load cost data from localStorage
     */
    loadCostData() {
        const data = localStorage.getItem('claude_cost_data');
        if (data) {
            const parsed = JSON.parse(data);
            this.totalCost = parsed.totalCost || 0;
            this.callCount = parsed.callCount || 0;
        }
    }

    /**
     * Reset cost tracking
     */
    resetCosts() {
        this.totalCost = 0;
        this.callCount = 0;
        localStorage.removeItem('claude_cost_data');
    }

    /**
     * Clear conversation history
     */
    clearHistory() {
        this.conversationHistory = [];
    }

    /**
     * Clear cache
     */
    clearCache() {
        this.cache.clear();
    }
}

// Initialize Claude assistant
// Note: API calls are now proxied through backend to keep keys secure
const claude = new ClaudeAssistant('placeholder-key-not-used');
