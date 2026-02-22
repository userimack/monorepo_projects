import streamlit as st
import pandas as pd
import subprocess
import os
from datetime import datetime
from src.infrastructure.repository import JsonPaperRepository

# Page configuration
st.set_page_config(
    page_title="ArXiv Research Paper Tracker",
    page_icon="📚",
    layout="wide"
)

# Custom CSS for glassmorphism and modern design
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    
    * {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    }
    
    .paper-card {
        background: rgba(255, 255, 255, 0.85);
        backdrop-filter: blur(10px);
        border-radius: 16px;
        padding: 24px;
        margin-bottom: 20px;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.07), 0 1px 3px rgba(0, 0, 0, 0.06);
        border: 1px solid rgba(255, 255, 255, 0.18);
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }
    
    .paper-card:hover {
        transform: translateY(-4px);
        box-shadow: 0 12px 24px rgba(0, 0, 0, 0.12), 0 4px 8px rgba(0, 0, 0, 0.08);
    }
    
    .ai-badge {
        display: inline-block;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 6px 14px;
        border-radius: 20px;
        font-size: 12px;
        font-weight: 600;
        letter-spacing: 0.5px;
        text-transform: uppercase;
        margin-left: 12px;
    }
    
    .agent-insights {
        background: linear-gradient(to right, rgba(102, 126, 234, 0.1), rgba(118, 75, 162, 0.05));
        border-left: 4px solid #667eea;
        padding: 20px;
        border-radius: 8px;
        margin: 16px 0;
    }
    
    .paper-title {
        font-size: 22px;
        font-weight: 700;
        color: #1a202c;
        margin-bottom: 12px;
        line-height: 1.4;
    }
    
    .paper-meta {
        color: #718096;
        font-size: 14px;
        margin-bottom: 8px;
    }
    
    .topic-tag {
        display: inline-block;
        background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
        color: white;
        padding: 4px 12px;
        border-radius: 12px;
        font-size: 12px;
        font-weight: 500;
        margin-right: 8px;
    }
    
    .stButton>button {
        border-radius: 8px;
        font-weight: 500;
        transition: all 0.2s ease;
    }
    
    .stButton>button:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
    }
    
    h1 {
        color: #1a202c;
        font-weight: 700;
    }
    
    h2 {
        color: #2d3748;
        font-weight: 600;
    }
    
    h3 {
        color: #4a5568;
        font-weight: 600;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'selected_topic' not in st.session_state:
    st.session_state.selected_topic = None

def run_process_with_feedback(cmd, status_text="Processing..."):
    """Run subprocess with real-time feedback"""
    status_container = st.status(status_text, expanded=True)
    
    try:
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            shell=True
        )
        
        output_lines = []
        
        for line in iter(process.stdout.readline, ''):
            if not line:
                break
            
            output_lines.append(line)
            
            # Update status based on keywords
            if "Starting ArXiv" in line or "Searching" in line:
                status_container.update(label="🔍 Searching ArXiv...", state="running")
            elif "Filtered" in line or "papers from" in line:
                status_container.update(label="📄 Papers found, processing...", state="running")
            elif "Crew" in line or "Agent" in line or "agent" in line:
                status_container.update(label="🧠 AI Agent analyzing...", state="running")
            elif "Updated" in line or "repository" in line:
                status_container.update(label="💾 Saving insights...", state="running")
            elif "Research report ready" in line or "ready" in line:
                status_container.update(label="✅ Generating report...", state="running")
            
            # Display output in grey
            status_container.write(f"<span style='color: #718096; font-size: 13px;'>{line.strip()}</span>", unsafe_allow_html=True)
        
        process.wait()
        
        if process.returncode == 0:
            status_container.update(label="🚀 Done!", state="complete")
            return True
        else:
            status_container.update(label="❌ Error occurred", state="error")
            return False
            
    except Exception as e:
        status_container.update(label=f"❌ Error: {str(e)}", state="error")
        return False

def load_data():
    """Load paper data from repository"""
    repo = JsonPaperRepository()
    papers = repo.get_all()
    
    if not papers:
        return pd.DataFrame()
    
    df = pd.DataFrame(papers)
    
    # Parse dates
    if 'published' in df.columns:
        df['published_dt'] = pd.to_datetime(df['published'], errors='coerce')
        df['year'] = df['published_dt'].dt.year
        df['month'] = df['published_dt'].dt.month_name()
    
    return df

def render_paper_card(paper):
    """Render a single paper card"""
    has_ai_analysis = paper.get('ai_summary') is not None and paper.get('ai_summary') != ''
    
    # Card container
    st.markdown('<div class="paper-card">', unsafe_allow_html=True)
    
    # Header with title and badge
    title_html = f'<div class="paper-title">'
    if paper.get('link'):
        title_html += f'<a href="{paper["link"]}" target="_blank" style="text-decoration: none; color: inherit;">{paper["title"]}</a>'
    else:
        title_html += paper["title"]
    
    if has_ai_analysis:
        title_html += '<span class="ai-badge">🤖 Agent-Analyzed</span>'
    
    title_html += '</div>'
    st.markdown(title_html, unsafe_allow_html=True)
    
    # Meta information
    meta_parts = []
    if paper.get('published'):
        meta_parts.append(f"📅 {paper['published'][:10]}")
    if paper.get('authors') and len(paper['authors']) > 0:
        authors_str = ', '.join(paper['authors'][:3])
        if len(paper['authors']) > 3:
            authors_str += f" +{len(paper['authors']) - 3} more"
        meta_parts.append(f"👥 {authors_str}")
    
    if meta_parts:
        st.markdown(f'<div class="paper-meta">{" • ".join(meta_parts)}</div>', unsafe_allow_html=True)
    
    # Topic tag
    if paper.get('category'):
        st.markdown(f'<span class="topic-tag">{paper["category"]}</span>', unsafe_allow_html=True)
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    # Content - AI analysis or original abstract
    if has_ai_analysis:
        st.markdown('<div class="agent-insights">', unsafe_allow_html=True)
        st.markdown("**🤖 Agentic Summary**")
        st.write(paper['ai_summary'])
        
        if paper.get('problem_solved'):
            st.markdown("**💡 Problem Solved**")
            st.write(paper['problem_solved'])
        
        st.markdown('</div>', unsafe_allow_html=True)
        
        # Expander for original abstract
        if paper.get('summary'):
            with st.expander("📄 View Original Abstract"):
                st.write(paper['summary'])
    else:
        st.markdown("**📝 Original Abstract**")
        if paper.get('summary'):
            st.write(paper['summary'])
        else:
            st.write("_No abstract available_")
    
    # Footer with PDF link
    if paper.get('link'):
        st.markdown(f'<a href="{paper["link"]}" target="_blank" style="text-decoration: none;"><button style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; border: none; padding: 10px 20px; border-radius: 8px; cursor: pointer; font-weight: 500;">📄 Read PDF</button></a>', unsafe_allow_html=True)
    
    st.markdown('</div>', unsafe_allow_html=True)

# Main app
st.title("📚 ArXiv Research Paper Tracker")
st.markdown("*AI-powered research paper discovery and analysis*")
st.markdown("---")

# Sidebar
with st.sidebar:
    st.header("🎛️ Control Center")
    
    # Ask Tracker
    with st.expander("💬 Ask Tracker (Natural Language)", expanded=False):
        query = st.text_input("Enter your research query", placeholder="papers on LLMs from last week")
        if st.button("🚀 Run Research Agent"):
            if query:
                cmd = f'./run.sh --ask "{query}"'
                if run_process_with_feedback(cmd, "Processing your query..."):
                    st.rerun()
            else:
                st.warning("Please enter a query")
    
    # Quick Fetch
    with st.expander("⚡ Quick Fetch", expanded=False):
        col1, col2, col3 = st.columns(3)
        with col1:
            if st.button("🤖 Latest AI"):
                cmd = './run.sh --topics cs.AI --days 3'
                if run_process_with_feedback(cmd, "Fetching AI papers..."):
                    st.rerun()
        with col2:
            if st.button("🧠 Latest ML"):
                cmd = './run.sh --topics cs.LG --days 3'
                if run_process_with_feedback(cmd, "Fetching ML papers..."):
                    st.rerun()
        with col3:
            if st.button("👁️ Latest CV"):
                cmd = './run.sh --topics cs.CV --days 3'
                if run_process_with_feedback(cmd, "Fetching CV papers..."):
                    st.rerun()
    
    st.markdown("---")
    
    # Load data
    df = load_data()
    
    # Analysis Status Filter
    st.subheader("🔍 Filters")
    analysis_filter = st.radio(
        "Analysis Status",
        ["All", "Analyzed Only", "Pending Analysis"],
        key="analysis_filter"
    )
    
    # Content Filter
    search_query = st.text_input("🔎 Search Title/Summary", placeholder="Enter keywords...")
    
    # Topic Filter
    if not df.empty and 'category' in df.columns:
        st.markdown("**Topics**")
        
        # Get unique topics with counts
        topic_counts = df['category'].value_counts()
        
        # All Papers button
        if st.button("📚 All Papers", use_container_width=True):
            st.session_state.selected_topic = None
            st.rerun()
        
        # Topic buttons
        for topic, count in topic_counts.items():
            if topic:
                button_label = f"{topic} ({count})"
                if st.button(button_label, key=f"topic_{topic}", use_container_width=True):
                    st.session_state.selected_topic = topic
                    st.rerun()
    
    # Authors Filter
    if not df.empty and 'authors' in df.columns:
        all_authors = []
        for authors_list in df['authors']:
            if isinstance(authors_list, list):
                all_authors.extend(authors_list)
        
        unique_authors = sorted(set(all_authors))
        if unique_authors:
            selected_authors = st.multiselect("👥 Filter by Authors", unique_authors)
        else:
            selected_authors = []
    else:
        selected_authors = []
    
    # Time Filter
    if not df.empty and 'year' in df.columns:
        years = sorted(df['year'].dropna().unique(), reverse=True)
        if len(years) > 0:
            selected_year = st.selectbox("📅 Year", ["All"] + [int(y) for y in years])
        else:
            selected_year = "All"
        
        if 'month' in df.columns:
            months = df['month'].dropna().unique()
            if len(months) > 0:
                selected_months = st.multiselect("📆 Month", sorted(months))
            else:
                selected_months = []
        else:
            selected_months = []
    else:
        selected_year = "All"
        selected_months = []
    
    st.markdown("---")
    
    # Data Management
    with st.expander("⚙️ Data Management", expanded=False):
        if st.button("🗑️ Reset & Clear Data", type="secondary"):
            repo = JsonPaperRepository()
            repo.clear_all()
            st.success("Data cleared!")
            st.rerun()

# Main content area
if df.empty:
    st.info("👋 No papers found. Use the Quick Fetch buttons or Ask Tracker to get started!")
else:
    # Sorting
    col1, col2, col3 = st.columns([2, 1, 1])
    with col1:
        st.markdown(f"**Total Papers:** {len(df)}")
    with col3:
        sort_option = st.selectbox(
            "Sort by",
            ["Newest First", "Oldest First", "Title (A-Z)"],
            label_visibility="collapsed"
        )
    
    # Apply filters
    filtered_df = df.copy()
    
    # Analysis status filter
    if analysis_filter == "Analyzed Only":
        filtered_df = filtered_df[filtered_df['ai_summary'].notna() & (filtered_df['ai_summary'] != '')]
    elif analysis_filter == "Pending Analysis":
        filtered_df = filtered_df[filtered_df['ai_summary'].isna() | (filtered_df['ai_summary'] == '')]
    
    # Search filter
    if search_query:
        mask = (
            filtered_df['title'].str.contains(search_query, case=False, na=False) |
            filtered_df['summary'].str.contains(search_query, case=False, na=False)
        )
        filtered_df = filtered_df[mask]
    
    # Topic filter
    if st.session_state.selected_topic:
        filtered_df = filtered_df[filtered_df['category'] == st.session_state.selected_topic]
    
    # Authors filter
    if selected_authors:
        mask = filtered_df['authors'].apply(
            lambda x: any(author in selected_authors for author in x) if isinstance(x, list) else False
        )
        filtered_df = filtered_df[mask]
    
    # Year filter
    if selected_year != "All":
        filtered_df = filtered_df[filtered_df['year'] == selected_year]
    
    # Month filter
    if selected_months:
        filtered_df = filtered_df[filtered_df['month'].isin(selected_months)]
    
    # Apply sorting
    if sort_option == "Newest First":
        filtered_df = filtered_df.sort_values('published_dt', ascending=False)
    elif sort_option == "Oldest First":
        filtered_df = filtered_df.sort_values('published_dt', ascending=True)
    elif sort_option == "Title (A-Z)":
        filtered_df = filtered_df.sort_values('title')
    
    # Display results
    st.markdown(f"**Showing {len(filtered_df)} papers**")
    st.markdown("---")
    
    if filtered_df.empty:
        st.warning("No papers match your filters. Try adjusting your criteria.")
    else:
        # Render paper cards
        for idx, paper in filtered_df.iterrows():
            render_paper_card(paper.to_dict())
