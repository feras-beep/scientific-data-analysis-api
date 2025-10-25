"""
Scientific Data Analysis API
Main application entry point
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os

from app.config import settings
from app.database import init_db
from app.routers import projects, datasets, analyses, history, claude

# Initialize FastAPI app
app = FastAPI(
    title=settings.api_title,
    version=settings.api_version,
    description=settings.api_description,
)

# CORS middleware for frontend access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, restrict to specific domains
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create necessary directories
os.makedirs(settings.data_dir, exist_ok=True)
os.makedirs(settings.datasets_dir, exist_ok=True)
os.makedirs(settings.analyses_dir, exist_ok=True)
os.makedirs(settings.visualizations_dir, exist_ok=True)

# Initialize database
init_db()

# Include routers
app.include_router(projects.router)
app.include_router(datasets.router)
app.include_router(analyses.router)
app.include_router(history.router)
app.include_router(claude.router)

# Serve static frontend files
frontend_dir = os.path.join(os.path.dirname(__file__), "..", "frontend")
if os.path.exists(frontend_dir):
    app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="frontend")


@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "version": settings.api_version,
        "service": "Scientific Data Analysis API",
    }


@app.get("/api/info")
async def info():
    """API information and capabilities"""
    return {
        "title": settings.api_title,
        "version": settings.api_version,
        "description": settings.api_description,
        "endpoints": {
            "projects": "Manage research projects with context",
            "datasets": "Upload and manage datasets with versioning",
            "analyses": "Perform statistical analyses with full reproducibility",
            "history": "Access audit trail and operation history",
            "export": "Export code, methods sections, and notebooks",
        },
        "supported_analyses": [
            "descriptive_statistics",
            "table_one",
            "independent_t_test",
            "paired_t_test",
            "mann_whitney_u",
            "wilcoxon",
            "chi_square",
            "fisher_exact",
            "anova",
            "kruskal_wallis",
            "correlation",
            "linear_regression",
            "logistic_regression",
        ],
        "supported_visualizations": [
            "histogram",
            "box_plot",
            "scatter_plot",
            "bar_chart",
            "line_chart",
            "correlation_heatmap",
            "qq_plot",
            "residual_plot",
        ],
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )
