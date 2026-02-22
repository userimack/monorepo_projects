# Prompt: Build an Advanced ArXiv Research Paper Tracker Dashboard in Streamlit

You are an expert Python developer specializing in Streamlit and data visualization. Your task is to build a modern, high-fidelity Streamlit application (app.py) that serves as a dashboard for an AI-powered ArXiv research paper tracker.

The app must interact with a backend script (via subprocess) to fetch and analyze papers, and display the results in a beautiful, interactive card-based layout.

## 1. Visual Design & UI/UX (Critical)

- **Theme**: Modern, clean, and "glassmorphism" inspired.
- **Custom CSS**: Inject CSS via `st.markdown` to style:
    - `.paper-card`: White background with 85% opacity, blur effect, rounded corners, subtle shadow, and hover lift effect.
    - `.ai-badge`: Gradient badge (blue/purple) for "AGENT-ANALYZED".
    - `.agent-insights`: Special section for AI summaries with a left border accent.
    - Typography: Use system fonts or 'Inter'. High contrast for headings, softer colors for metadata.
- **Page Config**: Title "ArXiv Research Paper Tracker", Icon "📚", Layout "Wide".

## 2. Functionality & Architecture

### Data Source

- Import a repository class `from src.infrastructure.repository import JsonPaperRepository`.
- Load paper data using `repo.get_all()` and convert it to a Pandas DataFrame.
- The data contains: `title`, `link`, `summary`, `published`, `authors`, `category`, `ai_summary`, `problem_solved`.
- **Date Handling**: Parse `published` dates, extract Year and Month for filtering.

### Sidebar (The Control Center)

The sidebar should be organized into Expanders for cleanliness:

1. **Ask Tracker (Natural Language)**:
    - Input: Text field for queries like "papers on LLMs from last week".
    - Action: Button "Run Research Agent".
    - Logic: Execute `./run.sh --ask "query"` using `subprocess`.
2. **Quick Fetch**:
    - Buttons: "Latest AI", "Latest ML", "Latest CV".
    - Logic: Execute `./run.sh --topics cs.AI --days 3` (etc).
3. **Analysis Status Filter**:
    - Radio button: "All", "Analyzed Only", "Pending Analysis".
4. **Content Filter**:
    - Text Input: Search Title/Summary.
    - Dynamic Buttons: Generate buttons for each unique Topic/Category found in the data with counts (e.g., "[cs.AI](http://cs.ai/) (12)"). Clicking filters the view.
    - "All Papers" button to reset topic filter.
5. **Authors Filter**:
    - Multiselect: Filter by specific authors.
6. **Time Filter**:
    - Selectbox: Year.
    - Multiselect: Month.
7. **Data Management**:
    - Button "Reset & Clear Data": Wipes data/papers.json (writes empty list) and reruns app.

### Main Content Area

1. **Sorting**: Sidebar dropdown for "Newest First", "Oldest First", "Title (A-Z)".
2. **Display Logic**:
    - Iterate through filtered papers.
    - Render each paper as a **Card** (Container with border).
    - **Header**: Title (clickable link to ArXiv web), Badge (if AI analyzed).
    - **Meta**: Date, Authors, Topic (styled tag).
    - **Content**:
        - If `ai_summary` exists: Display "🤖 Agentic Summary" and "💡 Problem Solved" in a styled box (`.agent-insights`). Provide an `st.expander` to view the original abstract.
        - Else: Display "📝 Original Abstract".
    - **Footer**: "📄 Read PDF" link button.

### Real-time Feedback System

- Implement a helper function run_process_with_feedback(cmd, status_text) that:
    - Uses `st.status` (expanded).
    - Runs the command via `subprocess.Popen` (streaming stdout).
    - Parses specific keywords in stdout to update the status label and state dynamically:
        - "Starting ArXiv" -> "🔍 Searching..."
        - "Filtered" -> "📄 Papers found..."
        - "Crew"/"Agent" -> "🧠 AI Agent thinking..."
        - "Updated" -> "💾 Saving insights..."
        - "Research report ready" -> "✅ Generating report..."
    - Shows raw logs in grey text.
    - Updates to "🚀 Done!" when finished.

## 3. Implementation Details

- Use `st.session_state` to persist the selected topic filter across reruns.
- Ensure robust error handling for missing columns in the DataFrame.
- Ensure the app mimics the exact structure and style of the provided description.

**Generate the complete `app.py` code.**