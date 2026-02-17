# ArXiv Research Monitor

A local Python application that automates the daily monitoring and summarization of new ArXiv research papers.

## Features

- **Automated Paper Discovery**: Fetches new papers from ArXiv in the last 24 hours for any specified topic
- **Intelligent Filtering**: Filters papers by publication date to ensure only recent submissions are included
- **Formatted Reports**: Generates Markdown reports with structured summaries and problem statements
- **Multiple Execution Modes**: 
  - Simple version (works out of the box)
  - Enhanced version (better formatting and analysis)
  - CrewAI version (when dependencies are resolved)

## Tech Stack

- **Python 3.11+**
- **ArXiv Library**: For fetching research papers
- **CrewAI**: For agent orchestration (optional)
- **LangChain Community**: For LLM integration (optional)

## Quick Start

1. **Setup Environment**:
   ```bash
   # Create virtual environment
   uv venv --python 3.11
   
   # Activate environment
   source .venv/bin/activate
   
   # Install dependencies
   uv pip install arxiv
   ```

2. **Run the Application**:
   ```bash
   # Simple version (recommended for first use)
   python simple_main.py
   
   # Enhanced version with better formatting
   python enhanced_main.py
   ```

3. **Example Usage**:
   ```
   Enter ArXiv topic (default: cs.AI): cs.LG
   Searching for papers in topic: cs.LG
   Starting the research monitoring process...
   Report saved to: daily_report_2026-02-17.md
   ```

## File Structure

```
├── requirements.txt          # Project dependencies
├── pyproject.toml           # Project configuration
├── tools.py                 # ArXiv search tool implementation
├── simple_main.py          # Simple version without CrewAI
├── enhanced_main.py        # Enhanced version with better formatting
├── main.py                 # Full CrewAI version (requires additional setup)
├── test_arxiv.py           # Test script for ArXiv functionality
└── daily_report_*.md       # Generated reports
```

## Usage Examples

### Topics to Search
- `cs.AI` - Artificial Intelligence
- `cs.LG` - Machine Learning
- `cs.CV` - Computer Vision
- `cs.CL` - Computation and Language
- `stat.ML` - Machine Learning (Statistics)

### Report Format
Each generated report includes:
- Paper title and direct PDF link
- 2-sentence summary
- Problem solved statement
- Publication timestamp

## Advanced Setup

For the full CrewAI experience with local LLM integration:

1. **Install Ollama**:
   ```bash
   # Install Ollama (macOS)
   brew install ollama
   
   # Start Ollama server
   ollama serve
   
   # Pull Llama3 model
   ollama pull llama3
   ```

2. **Install Additional Dependencies**:
   ```bash
   uv pip install crewai langchain-community
   ```

3. **Run Full Version**:
   ```bash
   python main.py
   ```

## Configuration

### Customizing Search Parameters

Edit `tools.py` to modify:
- `max_results`: Number of papers to fetch
- Date filtering logic
- Search query parameters

### Report Customization

Edit `enhanced_main.py` to modify:
- Report formatting
- Summary extraction logic
- Problem-solving analysis

## Troubleshooting

### Common Issues

1. **ModuleNotFoundError**: Ensure virtual environment is activated
2. **No papers found**: Try different topics or expand date range
3. **CrewAI import errors**: Use simple_main.py instead

### Dependencies

If encountering dependency issues:
```bash
# Clean install
rm -rf .venv
uv venv --python 3.11
source .venv/bin/activate
uv pip install arxiv
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

MIT License - feel free to use and modify for your research needs.

## Future Enhancements

- [ ] Integration with more LLM providers
- [ ] Email notification system
- [ ] Web interface
- [ ] Multiple topic monitoring
- [ ] Citation export functionality
- [ ] Paper categorization and tagging
