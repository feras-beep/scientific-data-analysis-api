/**
 * API Client for Scientific Data Analysis Platform
 */

class APIClient {
    constructor() {
        this.baseURL = 'http://localhost:8000/api';
        this.apiKey = 'my-secret-api-key-change-this-in-production';
    }

    async request(endpoint, options = {}) {
        const url = `${this.baseURL}${endpoint}`;
        const headers = {
            'X-API-Key': this.apiKey,
            ...options.headers
        };

        // Don't set Content-Type for FormData (browser will set it with boundary)
        if (!(options.body instanceof FormData)) {
            headers['Content-Type'] = 'application/json';
        }

        try {
            const response = await fetch(url, {
                ...options,
                headers
            });

            if (!response.ok) {
                const error = await response.json().catch(() => ({ detail: 'Request failed' }));
                throw new Error(error.detail || `HTTP ${response.status}`);
            }

            return await response.json();
        } catch (error) {
            console.error('API Error:', error);
            throw error;
        }
    }

    // Projects
    async createProject(projectData) {
        return this.request('/projects', {
            method: 'POST',
            body: JSON.stringify(projectData)
        });
    }

    async getProjects() {
        return this.request('/projects');
    }

    async getProject(projectId) {
        return this.request(`/projects/${projectId}`);
    }

    async updateProject(projectId, data) {
        return this.request(`/projects/${projectId}`, {
            method: 'PUT',
            body: JSON.stringify(data)
        });
    }

    async suggestAnalyses(projectId, datasetId = null) {
        const endpoint = `/projects/${projectId}/suggest-analyses`;
        const params = datasetId ? `?dataset_id=${datasetId}` : '';
        return this.request(endpoint + params, {
            method: 'POST'
        });
    }

    // Datasets
    async uploadDataset(file, projectId = null, description = null) {
        const formData = new FormData();
        formData.append('file', file);
        if (projectId) formData.append('project_id', projectId);
        if (description) formData.append('description', description);

        return this.request('/datasets', {
            method: 'POST',
            body: formData
        });
    }

    async getDatasets(projectId = null) {
        const params = projectId ? `?project_id=${projectId}` : '';
        return this.request('/datasets' + params);
    }

    async getDataset(datasetId, includePreview = true) {
        const params = includePreview ? '?include_preview=true' : '';
        return this.request(`/datasets/${datasetId}` + params);
    }

    async linkDatasetToProject(datasetId, projectId) {
        return this.request(`/datasets/${datasetId}/link-project`, {
            method: 'POST',
            body: JSON.stringify({ project_id: projectId })
        });
    }

    // Analyses
    async runAnalysis(analysisRequest) {
        return this.request('/analyses', {
            method: 'POST',
            body: JSON.stringify(analysisRequest)
        });
    }

    async getAnalyses(filters = {}) {
        const params = new URLSearchParams(filters).toString();
        return this.request('/analyses' + (params ? `?${params}` : ''));
    }

    async getAnalysis(analysisId, includeCode = false) {
        const params = includeCode ? '?include_code=true' : '';
        return this.request(`/analyses/${analysisId}` + params);
    }

    async getAnalysisCode(analysisId) {
        return this.request(`/analyses/${analysisId}/code`);
    }

    async getAnalysisProvenance(analysisId) {
        return this.request(`/analyses/${analysisId}/provenance`);
    }

    // History
    async getHistory(filters = {}) {
        const params = new URLSearchParams(filters).toString();
        return this.request('/history' + (params ? `?${params}` : ''));
    }

    async getProjectHistory(projectId) {
        return this.request(`/history/projects/${projectId}`);
    }
}

// Export singleton instance
const api = new APIClient();
