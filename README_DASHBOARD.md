# ArXiv Research Paper Tracker Dashboard

A modern, AI-powered Streamlit dashboard for monitoring and analyzing ArXiv research papers with beautiful glassmorphism UI.

## 🌟 Features

### Dashboard Capabilities
- **Modern Glassmorphism UI**: Beautiful card-based layout with blur effects and smooth animations
- **Real-time Paper Fetching**: Fetch latest papers from ArXiv with live progress feedback
- **AI Analysis Ready**: Support for agent-analyzed papers with special highlighting
- **Advanced Filtering**: Filter by topic, authors, date, analysis status, and keywords
- **Interactive Cards**: Hover effects, expandable abstracts, and direct PDF links
- **Natural Language Queries**: Ask the tracker in plain English (backend ready)

### Key Components
1. **Ask Tracker**: Natural language interface for research queries
2. **Quick Fetch**: One-click buttons for AI, ML, and CV papers
3. **Smart Filters**: Multi-dimensional filtering system
4. **Paper Cards**: Rich, interactive paper display with AI insights
5. **Data Management**: Easy reset and clear functionality

## 🚀 Quick Start

### 1. Setup Environment

```bash
# Create virtual environment with Python 3.11
uv venv --python 3.11

# Activate environment
source .venv/bin/activate

# Install dependencies
uv pip install -r requirements.txt
```

### 2. Fetch Some Papers

```bash
# Fetch latest AI papers
./run.sh --topics cs.AI --days 1

# Fetch multiple topics
./run.sh --topics cs.AI cs.LG cs.CV --days 3
```

### 3. Launch Dashboard

```bash
streamlit run app.py
```

The dashboard will open in your browser at `http://localhost:8501`

## 📁 Project Structure

```
├── app.py                          # Main Streamlit dashboard
├── fetch_papers.py                 # Backend paper fetching script
├── run.sh                          # Shell script wrapper
├── tools.py                        # ArXiv search tool
├── src/
│   └── infrastructure/
│       └── repository.py           # JSON data persistence layer
├── data/
│   └── papers.json                 # Paper database (auto-created)
├── requirements.txt                # Python dependencies
└── README_DASHBOARD.md            # This file
```

## 🎨 Dashboard Features

### Sidebar Controls

#### 💬 Ask Tracker
Enter natural language queries like:
- "papers on LLMs from last week"
- "recent computer vision research"
- "machine learning papers about transformers"

#### ⚡ Quick Fetch
Pre-configured buttons for common topics:
- **Latest AI** (cs.AI)
- **Latest ML** (cs.LG)
- **Latest CV** (cs.CV)

#### 🔍 Filters
- **Analysis Status**: All / Analyzed Only / Pending Analysis
- **Search**: Keyword search in titles and summaries
- **Topics**: Dynamic buttons with paper counts
- **Authors**: Multi-select author filter
- **Time**: Year and month filters
- **Data Management**: Reset and clear database

### Main Content Area

#### Paper Cards
Each paper is displayed as a beautiful card with:
- **Title**: Clickable link to ArXiv
- **Badge**: "AGENT-ANALYZED" for AI-processed papers
- **Metadata**: Date, authors, topic tag
- **Content**: 
  - AI Summary (if analyzed)
  - Problem Solved statement
  - Original abstract (expandable)
- **Actions**: Direct PDF link button

#### Sorting Options
- Newest First
- Oldest First
- Title (A-Z)

## 🛠️ Usage Examples

### Fetch Papers

```bash
# Fetch AI papers from last 24 hours
./run.sh --topics cs.AI

# Fetch multiple topics with custom timeframe
./run.sh --topics cs.AI cs.LG stat.ML --days 7

# Natural language query (coming soon)
./run.sh --ask "papers about neural networks"
```

### Using the Dashboard

1. **Start Fresh**: Click "Reset & Clear Data" to start with empty database
2. **Fetch Papers**: Use Quick Fetch buttons or run shell commands
3. **Filter**: Use sidebar filters to narrow down papers
4. **Explore**: Click on paper titles or PDF buttons to read
5. **Sort**: Change sorting to organize papers your way

## 🎯 ArXiv Topics

Common topics you can fetch:

### Computer Science
- `cs.AI` - Artificial Intelligence
- `cs.LG` - Machine Learning
- `cs.CV` - Computer Vision
- `cs.CL` - Computation and Language
- `cs.NE` - Neural and Evolutionary Computing
- `cs.RO` - Robotics

### Statistics
- `stat.ML` - Machine Learning (Statistics)
- `stat.ME` - Methodology

### Mathematics
- `math.OC` - Optimization and Control
- `math.ST` - Statistics Theory

## 🔧 Advanced Configuration

### Customizing Fetch Parameters

Edit `fetch_papers.py` to modify:
- Maximum results per topic
- Date filtering logic
- Paper parsing rules

### Styling the Dashboard

Edit `app.py` CSS section to customize:
- Colors and gradients
- Card styling
- Typography
- Animations

### Repository Configuration

Edit `src/infrastructure/repository.py` to:
- Change storage location
- Add custom queries
- Implement additional filters

## 📊 Data Structure

Papers are stored in JSON format with the following fields:

```json
{
  "title": "Paper Title",
  "link": "https://arxiv.org/pdf/...",
  "summary": "Original abstract text",
  "published": "2026-02-17 18:59:42+00:00",
  "authors": ["Author 1", "Author 2"],
  "category": "cs.AI",
  "ai_summary": "AI-generated summary (optional)",
  "problem_solved": "Problem statement (optional)"
}
```

## 🚦 Real-time Feedback

The dashboard provides live feedback when fetching papers:
- 🔍 Searching ArXiv...
- 📄 Papers found, processing...
- 🧠 AI Agent analyzing...
- 💾 Saving insights...
- ✅ Generating report...
- 🚀 Done!

## 🐛 Troubleshooting

### Dashboard won't start
```bash
# Ensure Streamlit is installed
uv pip install streamlit

# Check Python version
python --version  # Should be 3.11+
```

### No papers showing
```bash
# Fetch some papers first
./run.sh --topics cs.AI

# Check data file exists
ls -la data/papers.json
```

### Filters not working
- Refresh the page (Ctrl+R / Cmd+R)
- Clear filters by clicking "All Papers"
- Check browser console for errors

### Run script permission denied
```bash
chmod +x run.sh
```

## 🔮 Future Enhancements

- [ ] AI-powered paper analysis with local LLM
- [ ] Email notifications for new papers
- [ ] Export to BibTeX/EndNote
- [ ] Paper recommendations based on interests
- [ ] Collaborative features (shared collections)
- [ ] Citation network visualization
- [ ] Reading list management
- [ ] PDF viewer integration

## 📝 Development

### Running Tests
```bash
# Test ArXiv fetching
python test_arxiv.py

# Test repository
python -c "from src.infrastructure.repository import JsonPaperRepository; repo = JsonPaperRepository(); print(len(repo.get_all()))"
```

### Adding New Features

1. Backend changes: Edit `fetch_papers.py` or `tools.py`
2. UI changes: Edit `app.py`
3. Data layer: Edit `src/infrastructure/repository.py`
4. Test thoroughly before committing

## 📄 License

MIT License - Feel free to use and modify for your research needs.

## 🤝 Contributing

Contributions welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 🙏 Acknowledgments

- ArXiv for providing open access to research papers
- Streamlit for the amazing dashboard framework
- The open-source community for inspiration

---

**Happy Research! 📚🔬**
