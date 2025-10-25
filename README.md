# Scientific Data Analysis API & Dashboard

A reproducible scientific data analysis platform with AI-powered analysis planning and statistical test execution.

## Features

### Backend (FastAPI)
- REST API for data analysis with full provenance tracking
- Statistical analyses: t-tests, Mann-Whitney U, chi-square, descriptive stats
- Dataset management with versioning and SHA-256 hashing
- Project management for research questions and study designs
- Complete audit trail and reproducibility tracking

### Frontend
- 3-panel interface: Chat + Code + Results
- Natural language interaction
- Drag & drop dataset upload
- Live Python code display
- Built-in statistical knowledge base

### AI Integration
- Claude-powered intelligent analysis planning
- Variable identification and derivation suggestions
- Statistical test recommendations with rationale

## Quick Start

1. Install dependencies:
```bash
cd backend
pip install -r requirements.txt
```

2. Create `.env` file in backend directory with your API keys

3. Start server:
```bash
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

4. Open http://localhost:8000

## Usage

- Type `create project` to start
- Drag & drop your CSV/Excel dataset
- Type `describe` for descriptive statistics
- Ask "How can I analyze X?" for intelligent planning
- Type `suggest` for test recommendations

## Tech Stack

- **Backend**: FastAPI, SQLAlchemy, Pandas, SciPy
- **Frontend**: HTML/CSS/JavaScript (no build needed)
- **AI**: Anthropic Claude API

## Security

⚠️ Change default API keys before use!
⚠️ Current setup is for local development only

## License

MIT License
