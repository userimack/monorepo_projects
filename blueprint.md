# Research Paper Tracker - Architecture Blueprints

## Project Goal
Create a production-ready Python application that automates the monitoring, summarization, and browsing of ArXiv research papers. The system uses CrewAI for orchestration, Ollama for local LLM processing, and Streamlit for an interactive web interface.

## Tech Stack
-   **Core**: Python 3.11+
-   **Orchestration**: CrewAI
-   **LLM**: Ollama (Llama3) or OpenAI/DeepSeek (via API)
-   **Web App**: Streamlit
-   **Data Fetching**: ArXiv API
-   **Monitoring**: AgentOps, Opik, LangSmith

## Architecture Overview

### 1. Modular Design (`src/`)
The codebase is refactored into a modular structure for reliability and maintainability:
-   **`src/core`**: Contains Agent and Task definitions.
-   **`src/tools`**: Hosts the `ArxivSearchTool`, responsible for fetching papers.
-   **`src/utils`**:
    -   `persistence.py`: Safe wrapper for saving data to `data/papers.json`. Ensures failures don't crash the app.
    -   `monitoring.py`: Safe wrapper for initializing observability tools.

### 2. Data Flow
1.  **Input**: User defines topic/query and date range (CLI or Config).
2.  **Fetch**: `Research Monitor` agent uses `ArxivSearchTool` to query ArXiv.
3.  **Persistence**: Papers are immediately saved to `data/papers.json` (unstructured -> structured).
4.  **Analysis**: `Research Analyst` agent summarizes the papers using LLM.
5.  **Output**:
    -   Markdown Report: `Month_Year/Topic_Date.md`
    -   Web Interface: Streamlit app reads `data/papers.json` for browsing.

### 3. Key Components

#### `main.py` (Entry Point)
-   Loads configuration (`config.yaml` / `.env`).
-   Initializes LLM and Monitoring.
-   Sets up Agents and Tasks.
-   Executes the CrewAI process.
-   Handles error logging and report generation.

#### `app.py` (Web Interface)
-   **Tech**: Streamlit.
-   **Features**:
    -   **Card View**: Displays papers with Title, Author, Date, and Summary.
    -   **Smart Filters**: Filter by Year, Topic, or Keyword search.
    -   **Direct Links**: One-click access to PDF.
-   **Data Source**: Reads from local `data/papers.json`.

#### `src/tools/search.py` (Tooling)
-   Advanced Date Search: Support for `--year`, `--start-date`, `--end-date`.
-   Integration: Calls `src.utils.persistence.save_papers` automatically on fetch.

## Deployment
-   **Docker**: Containerized deployment available via `Dockerfile`.
-   **Streamlit Cloud**: Supports easy demo deployment (ephemeral data).
-   **Manual**: Standard Python/Virtualenv setup.
See `deploy.md` for detailed instructions.