import argparse
from datetime import datetime
from tools import ArxivSearchTool
from src.infrastructure.repository import JsonPaperRepository


def parse_paper_data(papers_text: str) -> list:
    """Parse the raw paper text into structured data"""
    if "No new papers found" in papers_text or "Error searching" in papers_text:
        return []
    
    papers = []
    paper_blocks = papers_text.split("---\n")
    
    for block in paper_blocks:
        if not block.strip():
            continue
        
        lines = block.strip().split('\n')
        paper = {}
        
        for line in lines:
            if line.startswith("Title:"):
                paper['title'] = line.replace("Title:", "").strip()
            elif line.startswith("PDF URL:"):
                paper['link'] = line.replace("PDF URL:", "").strip()
            elif line.startswith("Abstract:"):
                paper['summary'] = line.replace("Abstract:", "").strip()
            elif line.startswith("Published:"):
                paper['published'] = line.replace("Published:", "").strip()
        
        if paper.get('title') and paper.get('link'):
            # Extract authors from abstract if available (simplified)
            paper['authors'] = []
            paper['category'] = ""
            paper['ai_summary'] = None
            paper['problem_solved'] = None
            papers.append(paper)
    
    return papers


def fetch_papers(topics: list, days: int = 1):
    """Fetch papers from ArXiv for given topics"""
    print(f"Starting ArXiv search for topics: {', '.join(topics)}")
    
    arxiv_tool = ArxivSearchTool()
    repo = JsonPaperRepository()
    
    all_papers = []
    
    for topic in topics:
        print(f"\n🔍 Searching {topic}...")
        papers_text = arxiv_tool.run(topic)
        
        if "No new papers found" not in papers_text:
            papers = parse_paper_data(papers_text)
            
            # Add category to each paper
            for paper in papers:
                paper['category'] = topic
            
            all_papers.extend(papers)
            print(f"📄 Filtered {len(papers)} papers from {topic}")
    
    if all_papers:
        repo.add_papers(all_papers)
        print(f"\n💾 Updated repository with {len(all_papers)} papers")
        print(f"✅ Research report ready! Total papers in database: {len(repo.get_all())}")
    else:
        print("\n⚠️ No new papers found for the specified topics")
    
    return all_papers


def main():
    parser = argparse.ArgumentParser(description='Fetch ArXiv papers')
    parser.add_argument('--topics', nargs='+', default=['cs.AI'], 
                        help='ArXiv topics to search (e.g., cs.AI cs.LG)')
    parser.add_argument('--days', type=int, default=1,
                        help='Number of days to look back')
    parser.add_argument('--ask', type=str, default=None,
                        help='Natural language query (not yet implemented)')
    
    args = parser.parse_args()
    
    if args.ask:
        print(f"🤖 Processing query: {args.ask}")
        print("⚠️ Natural language queries not yet implemented. Using default topics.")
    
    fetch_papers(args.topics, args.days)


if __name__ == "__main__":
    main()
