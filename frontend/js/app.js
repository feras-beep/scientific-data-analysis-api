/**
 * Main Application Logic
 */

class DataAnalysisApp {
    constructor() {
        this.currentProject = null;
        this.currentDataset = null;
        this.currentAnalysis = null;

        this.init();
    }

    init() {
        this.setupEventListeners();
        this.loadInitialState();
    }

    setupEventListeners() {
        // Chat input
        const chatInput = document.getElementById('chatInput');
        const sendBtn = document.getElementById('sendBtn');

        sendBtn.addEventListener('click', () => this.handleSendMessage());
        chatInput.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                this.handleSendMessage();
            }
        });

        // Auto-resize textarea
        chatInput.addEventListener('input', function() {
            this.style.height = 'auto';
            this.style.height = (this.scrollHeight) + 'px';
        });

        // File upload
        const uploadZone = document.getElementById('uploadZone');
        const fileInput = document.getElementById('fileInput');
        const browseBtn = document.getElementById('browseBtn');

        browseBtn.addEventListener('click', () => fileInput.click());
        fileInput.addEventListener('change', (e) => this.handleFileSelect(e.target.files));

        // Drag and drop
        uploadZone.addEventListener('dragover', (e) => {
            e.preventDefault();
            uploadZone.classList.add('drag-over');
        });

        uploadZone.addEventListener('dragleave', () => {
            uploadZone.classList.remove('drag-over');
        });

        uploadZone.addEventListener('drop', (e) => {
            e.preventDefault();
            uploadZone.classList.remove('drag-over');
            this.handleFileSelect(e.dataTransfer.files);
        });

        // New project button
        const newProjectBtn = document.getElementById('newProjectBtn');
        const newProjectModal = document.getElementById('newProjectModal');
        const newProjectForm = document.getElementById('newProjectForm');

        newProjectBtn.addEventListener('click', () => this.showModal(newProjectModal));
        newProjectForm.addEventListener('submit', (e) => this.handleCreateProject(e));

        // Modal close buttons
        document.querySelectorAll('.modal-close, .modal-cancel').forEach(btn => {
            btn.addEventListener('click', () => this.closeAllModals());
        });

        // Code actions
        document.getElementById('copyCodeBtn').addEventListener('click', () => this.copyCode());
        document.getElementById('downloadCodeBtn').addEventListener('click', () => this.downloadCode());
        document.getElementById('exportResultsBtn').addEventListener('click', () => this.exportResults());

        // Click outside modal to close
        document.querySelectorAll('.modal').forEach(modal => {
            modal.addEventListener('click', (e) => {
                if (e.target === modal) {
                    this.closeAllModals();
                }
            });
        });
    }

    async loadInitialState() {
        try {
            const projects = await api.getProjects();
            if (projects.projects && projects.projects.length > 0) {
                // Load the most recent project
                this.currentProject = projects.projects[0];
                this.updateProjectDisplay();
                this.addAssistantMessage(`Loaded project: **${this.currentProject.title}**. Upload a dataset to get started!`);
            }
        } catch (error) {
            console.error('Failed to load initial state:', error);
        }
    }

    // Message handling
    async handleSendMessage() {
        const chatInput = document.getElementById('chatInput');
        const message = chatInput.value.trim();

        if (!message) return;

        this.addUserMessage(message);
        chatInput.value = '';
        chatInput.style.height = 'auto';

        // Process the message
        await this.processUserMessage(message);
    }

    getLocalAnswer(lowerMessage) {
        // Common statistical questions with local answers
        const answers = {
            'p-value': '**P-value** is the probability of observing your data (or more extreme) if the null hypothesis were true. A small p-value (typically < 0.05) suggests your results are statistically significant, meaning they\'re unlikely to have occurred by chance alone.',

            't-test': '**T-test** compares the means of two groups to see if they\'re significantly different. Use it when:\n- You have a continuous outcome variable\n- You\'re comparing 2 groups\n- Data is roughly normally distributed\n\nExample: Comparing blood pressure between treatment vs control groups.',

            'chi-square': '**Chi-square test** examines the association between two categorical variables. Use it when:\n- Both variables are categorical (e.g., gender, smoking status)\n- You want to see if one variable affects the other\n\nExample: Is there a relationship between smoking status and lung cancer?',

            'mann-whitney': '**Mann-Whitney U test** (also called Wilcoxon rank-sum test) compares two groups\' distributions without assuming normality. It\'s the non-parametric alternative to the t-test. Use it when:\n- Data is not normally distributed\n- You have ordinal data or skewed continuous data',

            'effect size': '**Effect size** measures the magnitude of a difference, not just whether it\'s statistically significant. Common measures:\n- **Cohen\'s d**: For t-tests (small: 0.2, medium: 0.5, large: 0.8)\n- **Cramér\'s V**: For chi-square tests\n\nEffect size tells you if the difference is practically important, not just statistically significant.',

            'confidence interval': '**Confidence Interval (CI)** is a range of values likely to contain the true population parameter. A 95% CI means: if we repeated the study 100 times, about 95 of the intervals would contain the true value.\n\nExample: Mean difference = 5 points, 95% CI: [2, 8] means we\'re 95% confident the true difference is between 2 and 8 points.',
        };

        for (const [keyword, answer] of Object.entries(answers)) {
            if (lowerMessage.includes(keyword)) {
                return answer;
            }
        }

        return null;
    }

    async processUserMessage(message) {
        const lowerMessage = message.toLowerCase();

        // Simple commands - handle locally (no API call needed)

        // Create project intent
        if (lowerMessage.includes('create') && lowerMessage.includes('project')) {
            document.getElementById('newProjectModal').classList.add('active');
            this.addAssistantMessage("Great! I've opened the project creation form. Fill in your research details.");
            return;
        }

        // Upload dataset intent
        if (lowerMessage.includes('upload') && !lowerMessage.includes('how') && !lowerMessage.includes('why')) {
            this.addAssistantMessage("You can upload your dataset by:\n1. Dragging and dropping a CSV/Excel file into the upload zone\n2. Clicking 'Browse Files'\n3. Or just drag your file anywhere in the chat!");
            return;
        }

        // Suggest analyses
        if (lowerMessage.includes('suggest') && lowerMessage.includes('analys')) {
            if (!this.currentProject) {
                this.addAssistantMessage("Please create a project first, then upload a dataset.");
                return;
            }
            if (!this.currentDataset) {
                this.addAssistantMessage("Please upload a dataset first.");
                return;
            }

            await this.getSuggestions();
            return;
        }

        // Run analysis (simple command)
        if (lowerMessage.startsWith('run') && !lowerMessage.includes('?')) {
            if (!this.currentDataset) {
                this.addAssistantMessage("Please upload a dataset first.");
                return;
            }

            // Check for specific analysis types
            if (lowerMessage.includes('t-test') || lowerMessage.includes('t test')) {
                await this.getSuggestions();
                return;
            }

            await this.getSuggestions();
            return;
        }

        // Help
        if (lowerMessage === 'help') {
            this.showHelp();
            return;
        }

        // Cost stats
        if (lowerMessage.includes('cost') && lowerMessage.includes('stat')) {
            this.showCostStats();
            return;
        }

        // Number selection for suggested analyses
        if (this.currentSuggestions && /^[0-9]+$/.test(message.trim())) {
            const index = parseInt(message.trim()) - 1;
            if (index >= 0 && index < this.currentSuggestions.length) {
                await this.runSuggestedAnalysis(index);
                return;
            }
        }

        // Run descriptive statistics
        if (lowerMessage.includes('descriptive') || lowerMessage === 'describe') {
            if (!this.currentDataset) {
                this.addAssistantMessage("Please upload a dataset first.");
                return;
            }
            await this.runDescriptiveStats();
            return;
        }

        // Get suggestions / tests
        if (lowerMessage.includes('suggest') || lowerMessage.includes('test') || lowerMessage.includes('analysis')) {
            if (!this.currentDataset) {
                this.addAssistantMessage("Please upload a dataset first to get analysis suggestions.");
                return;
            }
            await this.getSuggestions();
            return;
        }

        // Statistical questions - answer locally
        const localAnswer = this.getLocalAnswer(lowerMessage);
        if (localAnswer) {
            this.addAssistantMessage(localAnswer);
            return;
        }

        // For everything else, use Claude for intelligent analysis planning
        if (this.currentProject && this.currentDataset) {
            this.addAssistantMessage("🤔 Let me analyze your research question and data...");
            await this.askClaudeForAnalysisPlan(message);
            return;
        }

        // Fallback for unrecognized commands
        this.addAssistantMessage(`I understand you want to: "${message}"\n\nI can help you with:\n- Creating research projects (type "create project")\n- Uploading and analyzing datasets (drag & drop files)\n- Running statistical tests (type "suggest" or "tests")\n- Getting analysis suggestions (type "suggest")\n\nTry these commands:\n- "suggest" - Get analysis suggestions\n- "tests" - See available statistical tests\n- "describe" - Run descriptive statistics`);
    }

    async runDescriptiveStats() {
        this.addAssistantMessage("Running descriptive statistics...");
        this.showLoading(true);

        try {
            const result = await api.runAnalysis({
                dataset_id: this.currentDataset.dataset_id,
                project_id: this.currentProject ? this.currentProject.project_id : null,
                analysis_type: 'descriptive_statistics',
                parameters: {}
            });

            this.currentAnalysis = result;
            this.showLoading(false);

            // Update code viewer
            this.displayCode(result.code_used);

            // Update results viewer
            this.displayResults(result);

            this.addAssistantMessage(`✅ **Descriptive statistics complete!**\n\nCheck the code and results panels.\n\n${result.summary}`);
            this.showToast('Analysis complete', 'success');

        } catch (error) {
            this.showLoading(false);
            this.addAssistantMessage(`❌ Analysis failed: ${error.message}`);
            this.showToast('Analysis failed', 'error');
        }
    }

    async askClaude(message) {
        try {
            // Build context
            const context = {
                project: this.currentProject,
                dataset: this.currentDataset,
                lastAnalysis: this.currentAnalysis
            };

            // Remove the "thinking" message
            const chatMessages = document.getElementById('chatMessages');
            const lastMessage = chatMessages.lastChild;
            if (lastMessage && lastMessage.textContent.includes('Let me think')) {
                lastMessage.remove();
            }

            // Ask Claude
            const response = await claude.ask(message, context);

            // Display response
            this.addAssistantMessage(response);

            // Show cost update
            this.updateCostDisplay();

        } catch (error) {
            this.addAssistantMessage(`❌ Sorry, I had trouble processing that: ${error.message}\n\nPlease try again or ask something else!`);
        }
    }

    async askClaudeForAnalysisPlan(message) {
        try {
            // Build detailed context for analysis planning
            const prompt = `I'm working on this research project:

**Research Question:** ${this.currentProject.research_question}
**Study Design:** ${this.currentProject.study_design}
**Hypothesis:** ${this.currentProject.hypothesis || 'Not specified'}

**Dataset:** ${this.currentDataset.filename}
- ${this.currentDataset.n_rows} rows (participants)
- ${this.currentDataset.n_columns} columns (variables)

**Available columns include:**
${this.currentDataset.column_names.slice(0, 50).join(', ')}${this.currentDataset.n_columns > 50 ? '... and more' : ''}

**User's question:** ${message}

Please help me:
1. Identify which variables I should use for analysis
2. Suggest any derived variables I might need to create (e.g., "time from diagnosis to surgery" = surgery_date - diagnosis_date)
3. Recommend the appropriate statistical test(s)
4. Explain the rationale

Be specific about variable names from my dataset.`;

            // Call Claude via backend proxy
            const response = await fetch('/claude/ask', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-API-Key': api.apiKey
                },
                body: JSON.stringify({
                    message: prompt,
                    max_tokens: 2048
                })
            });

            if (!response.ok) {
                throw new Error('Failed to get analysis plan from Claude');
            }

            const data = await response.json();

            // Remove "thinking" message
            const chatMessages = document.getElementById('chatMessages');
            const lastMessage = chatMessages.lastChild;
            if (lastMessage && lastMessage.textContent.includes('analyze your research')) {
                lastMessage.remove();
            }

            // Display Claude's analysis plan
            this.addAssistantMessage(`📋 **Analysis Plan:**\n\n${data.message}\n\n---\n\n**Available commands:**\n- Type "describe" to run descriptive statistics\n- Type the number of a suggested test to run it\n- Ask follow-up questions`);

        } catch (error) {
            console.error('Claude API error:', error);
            // Fallback to local suggestions
            this.addAssistantMessage(`❌ Couldn't reach Claude for intelligent planning: ${error.message}\n\nFalling back to local suggestions...`);
            await this.getSuggestions();
        }
    }

    // File handling
    async handleFileSelect(files) {
        if (files.length === 0) return;

        const file = files[0];
        const fileName = file.name;
        const fileExt = fileName.split('.').pop().toLowerCase();

        if (!['csv', 'xlsx', 'xls'].includes(fileExt)) {
            this.showToast('Please upload a CSV or Excel file', 'error');
            return;
        }

        this.addUserMessage(`📁 Uploading ${fileName}...`);
        this.showLoading(true);

        try {
            const result = await api.uploadDataset(
                file,
                this.currentProject ? this.currentProject.project_id : null,
                `Uploaded via chat interface`
            );

            this.currentDataset = result;
            this.showLoading(false);

            let message = `✅ **Dataset uploaded successfully!**\n\n`;
            message += `- **File**: ${result.filename}\n`;
            message += `- **Rows**: ${result.n_rows}\n`;
            message += `- **Columns**: ${result.n_columns}\n\n`;

            if (result.inferred_types) {
                message += `**Column Types Detected:**\n`;
                const types = Object.entries(result.inferred_types).slice(0, 5);
                types.forEach(([col, type]) => {
                    message += `- ${col}: ${type}\n`;
                });
                if (Object.keys(result.inferred_types).length > 5) {
                    message += `- ... and ${Object.keys(result.inferred_types).length - 5} more\n`;
                }
            }

            message += `\nWould you like me to suggest appropriate analyses?`;

            this.addAssistantMessage(message);

            // Automatically get suggestions
            if (this.currentProject) {
                setTimeout(() => this.getSuggestions(), 1000);
            }

        } catch (error) {
            this.showLoading(false);
            this.addAssistantMessage(`❌ Failed to upload dataset: ${error.message}`);
            this.showToast('Upload failed', 'error');
        }
    }

    // Project management
    async handleCreateProject(e) {
        e.preventDefault();

        const formData = {
            title: document.getElementById('projectTitle').value,
            research_question: document.getElementById('researchQuestion').value,
            hypothesis: document.getElementById('hypothesis').value || null,
            study_design: document.getElementById('studyDesign').value || null,
            variables: {
                primary_outcome: document.getElementById('primaryOutcome').value || null,
                independent_variable: document.getElementById('independentVariable').value || null
            }
        };

        this.showLoading(true);

        try {
            const result = await api.createProject(formData);
            this.currentProject = result;
            this.updateProjectDisplay();
            this.closeAllModals();
            this.showLoading(false);

            this.addAssistantMessage(`✅ **Project created successfully!**\n\n**${result.title}**\n\n${result.research_question}\n\nNext step: Upload your dataset!`);
            this.showToast('Project created', 'success');

            // Reset form
            document.getElementById('newProjectForm').reset();

        } catch (error) {
            this.showLoading(false);
            this.addAssistantMessage(`❌ Failed to create project: ${error.message}`);
            this.showToast('Failed to create project', 'error');
        }
    }

    // Analysis suggestions
    async getSuggestions() {
        if (!this.currentProject || !this.currentDataset) {
            this.addAssistantMessage("Need both a project and dataset to suggest analyses.");
            return;
        }

        this.addAssistantMessage("🔍 Analyzing your data and research context...");
        this.showLoading(true);

        try {
            const suggestions = await api.suggestAnalyses(
                this.currentProject.project_id,
                this.currentDataset.dataset_id
            );

            this.showLoading(false);

            let message = `**📊 Analysis Suggestions**\n\nBased on your ${this.currentProject.study_design || 'study'} and data:\n\n`;

            suggestions.suggested_analyses.slice(0, 3).forEach((analysis, index) => {
                message += `**${index + 1}. ${analysis.title || analysis.analysis_type}**\n`;
                message += `   ${analysis.rationale}\n\n`;
            });

            message += `Which analysis would you like to run? (Type the number or analysis name)`;

            this.addAssistantMessage(message);

            // Store suggestions for quick access
            this.currentSuggestions = suggestions.suggested_analyses;

        } catch (error) {
            this.showLoading(false);
            this.addAssistantMessage(`❌ Failed to get suggestions: ${error.message}`);
        }
    }

    // Run analysis based on suggestion
    async runSuggestedAnalysis(index) {
        if (!this.currentSuggestions || index >= this.currentSuggestions.length) {
            return;
        }

        const suggestion = this.currentSuggestions[index];

        this.addAssistantMessage(`Running ${suggestion.analysis_type}...`);
        this.showLoading(true);

        try {
            const result = await api.runAnalysis({
                dataset_id: this.currentDataset.dataset_id,
                project_id: this.currentProject.project_id,
                analysis_type: suggestion.analysis_type,
                parameters: suggestion.parameters || {}
            });

            this.currentAnalysis = result;
            this.showLoading(false);

            // Update code viewer
            this.displayCode(result.code_used);

            // Update results viewer
            this.displayResults(result);

            this.addAssistantMessage(`✅ **Analysis complete!**\n\nCheck the code and results panels.\n\n${result.summary}`);
            this.showToast('Analysis complete', 'success');

        } catch (error) {
            this.showLoading(false);
            this.addAssistantMessage(`❌ Analysis failed: ${error.message}`);
            this.showToast('Analysis failed', 'error');
        }
    }

    promptForAnalysisParameters(analysisType) {
        // Simple parameter collection - could be enhanced with a form
        this.addAssistantMessage(`To run ${analysisType}, I need:\n1. Outcome column name\n2. Groups column name\n\nExample: "outcome: systolic_bp, groups: treatment_group"`);
    }

    // Display functions
    displayCode(code) {
        const codeContent = document.getElementById('codeContent');
        codeContent.textContent = code;

        // Re-highlight with Prism
        if (window.Prism) {
            Prism.highlightElement(codeContent);
        }
    }

    displayResults(analysis) {
        const resultsViewer = document.getElementById('resultsViewer');

        let html = '';

        // Summary card
        html += `
            <div class="result-card">
                <h3><i class="fas fa-chart-line"></i> ${analysis.title || analysis.analysis_type}</h3>
                <p>${analysis.summary || ''}</p>
            </div>
        `;

        // Results table
        if (analysis.results) {
            html += `<div class="result-card">`;
            html += `<h3><i class="fas fa-table"></i> Statistical Results</h3>`;
            html += this.formatResults(analysis.results);
            html += `</div>`;
        }

        // Effect sizes
        if (analysis.effect_sizes) {
            html += `
                <div class="result-card">
                    <h3><i class="fas fa-bolt"></i> Effect Sizes</h3>
                    ${this.formatEffectSizes(analysis.effect_sizes)}
                </div>
            `;
        }

        // Assumptions
        if (analysis.assumptions_checked) {
            html += `
                <div class="result-card">
                    <h3><i class="fas fa-check-circle"></i> Assumptions Checked</h3>
                    ${this.formatAssumptions(analysis.assumptions_checked)}
                </div>
            `;
        }

        // Warnings
        if (analysis.warnings && analysis.warnings.length > 0) {
            html += `
                <div class="result-card" style="border-left: 4px solid var(--warning-color);">
                    <h3><i class="fas fa-exclamation-triangle"></i> Warnings</h3>
                    <ul>
                        ${analysis.warnings.map(w => `<li>${w}</li>`).join('')}
                    </ul>
                </div>
            `;
        }

        resultsViewer.innerHTML = html;
    }

    formatResults(results) {
        let html = '<table class="result-table"><tbody>';

        for (const [key, value] of Object.entries(results)) {
            if (typeof value === 'object' && value !== null) {
                html += `<tr><td colspan="2"><strong>${this.formatKey(key)}</strong></td></tr>`;
                for (const [subKey, subValue] of Object.entries(value)) {
                    html += `<tr><td>&nbsp;&nbsp;${this.formatKey(subKey)}</td><td class="stat-value">${this.formatValue(subValue)}</td></tr>`;
                }
            } else {
                html += `<tr><td><strong>${this.formatKey(key)}</strong></td><td class="stat-value">${this.formatValue(value)}</td></tr>`;
            }
        }

        html += '</tbody></table>';
        return html;
    }

    formatEffectSizes(effectSizes) {
        let html = '<table class="result-table"><tbody>';
        for (const [key, value] of Object.entries(effectSizes)) {
            html += `<tr><td><strong>${this.formatKey(key)}</strong></td><td class="stat-value">${this.formatValue(value)}</td></tr>`;
        }
        html += '</tbody></table>';
        return html;
    }

    formatAssumptions(assumptions) {
        let html = '<table class="result-table"><tbody>';
        for (const [key, value] of Object.entries(assumptions)) {
            if (typeof value === 'object' && value.interpretation) {
                html += `<tr><td><strong>${this.formatKey(key)}</strong></td><td>${value.interpretation}</td></tr>`;
            }
        }
        html += '</tbody></table>';
        return html;
    }

    formatKey(key) {
        return key.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
    }

    formatValue(value) {
        if (typeof value === 'number') {
            return value.toFixed(4);
        }
        if (typeof value === 'boolean') {
            return value ? 'Yes' : 'No';
        }
        return value;
    }

    // UI helpers
    addUserMessage(text) {
        this.addMessage(text, 'user');
    }

    addAssistantMessage(text) {
        this.addMessage(text, 'assistant');
    }

    addMessage(text, sender) {
        const chatMessages = document.getElementById('chatMessages');
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${sender}`;

        const contentDiv = document.createElement('div');
        contentDiv.className = 'message-content';

        // Parse markdown-style formatting
        const formattedText = text
            .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
            .replace(/\n/g, '<br>');

        contentDiv.innerHTML = `<p>${formattedText}</p>`;
        messageDiv.appendChild(contentDiv);
        chatMessages.appendChild(messageDiv);

        chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    updateProjectDisplay() {
        const projectNameEl = document.getElementById('currentProjectName');
        if (this.currentProject) {
            projectNameEl.textContent = this.currentProject.title;
        } else {
            projectNameEl.textContent = 'No Project Selected';
        }
    }

    showModal(modal) {
        modal.classList.add('active');
    }

    closeAllModals() {
        document.querySelectorAll('.modal').forEach(modal => {
            modal.classList.remove('active');
        });
    }

    showLoading(show) {
        const overlay = document.getElementById('loadingOverlay');
        if (show) {
            overlay.classList.add('active');
        } else {
            overlay.classList.remove('active');
        }
    }

    showToast(message, type = 'success') {
        const container = document.getElementById('toastContainer');
        const toast = document.createElement('div');
        toast.className = `toast ${type}`;
        toast.textContent = message;

        container.appendChild(toast);

        setTimeout(() => {
            toast.remove();
        }, 3000);
    }

    showHelp() {
        const helpText = `**Available Commands:**

**Projects**
- "Create a new project" - Start a new research project
- "Create RCT project" - Quick start for clinical trial

**Data**
- Drag and drop CSV/Excel files to upload
- "Upload dataset" - Instructions for uploading

**Analysis**
- "Suggest analyses" - Get AI recommendations
- "Run t-test" - Run specific statistical test
- "Run analysis" - General analysis request

**Ask Claude Anything! 🤖**
- "What is a p-value?"
- "When should I use ANOVA vs t-test?"
- "How do I interpret Cohen's d?"
- "Explain statistical power"

**Other**
- "Cost stats" - View API usage
- "Help" - Show this message

You can chat naturally and Claude will understand!`;

        this.addAssistantMessage(helpText);
    }

    showCostStats() {
        if (typeof claude === 'undefined') {
            this.addAssistantMessage("Claude AI is not available.");
            return;
        }

        const stats = claude.getCostStats();
        const message = `**💰 Claude API Usage**

**Total Spent:** $${stats.totalCost.toFixed(4)}
**API Calls:** ${stats.callCount}
**Average per Call:** $${stats.averageCostPerCall.toFixed(4)}
**Cached Responses:** ${stats.cacheHits} (saved you money!)

At this rate, you'll spend about **$${(stats.totalCost / Math.max(stats.callCount, 1) * 100).toFixed(2)}** per 100 questions.

💡 Tip: I automatically cache common questions to save costs!`;

        this.addAssistantMessage(message);
    }

    updateCostDisplay() {
        if (typeof claude === 'undefined') return;

        const stats = claude.getCostStats();

        // Update header with cost (if element exists)
        let costBadge = document.getElementById('costBadge');
        if (!costBadge) {
            costBadge = document.createElement('span');
            costBadge.id = 'costBadge';
            costBadge.className = 'cost-badge';
            document.querySelector('.header-info').prepend(costBadge);
        }

        costBadge.textContent = `💰 $${stats.totalCost.toFixed(3)}`;
        costBadge.title = `${stats.callCount} API calls`;
    }

    // Code actions
    copyCode() {
        const code = document.getElementById('codeContent').textContent;
        navigator.clipboard.writeText(code);
        this.showToast('Code copied to clipboard', 'success');
    }

    downloadCode() {
        if (!this.currentAnalysis) {
            this.showToast('No analysis code to download', 'warning');
            return;
        }

        const code = document.getElementById('codeContent').textContent;
        const blob = new Blob([code], { type: 'text/plain' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `analysis_${this.currentAnalysis.analysis_id}.py`;
        a.click();
        URL.revokeObjectURL(url);

        this.showToast('Code downloaded', 'success');
    }

    exportResults() {
        if (!this.currentAnalysis) {
            this.showToast('No results to export', 'warning');
            return;
        }

        const data = JSON.stringify(this.currentAnalysis, null, 2);
        const blob = new Blob([data], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `results_${this.currentAnalysis.analysis_id}.json`;
        a.click();
        URL.revokeObjectURL(url);

        this.showToast('Results exported', 'success');
    }
}

// Initialize app when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    window.app = new DataAnalysisApp();
});
