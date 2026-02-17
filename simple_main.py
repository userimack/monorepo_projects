import os
from datetime import datetime
from tools import ArxivSearchTool


def create_simple_report(topic: str) -> str:
    """
    Create a simple report without CrewAI - just using the ArxivSearchTool directly
    """
    arxiv_tool = ArxivSearchTool()
    
    print(f"Searching for papers in topic: {topic}")
    
    # Get papers using the tool
    papers_data = arxiv_tool.run(topic)
    
    if "No new papers found" in papers_data or "Error searching" in papers_data:
        return papers_data
    
    # Parse the papers data and create formatted report
    papers = papers_data.split("---\n")
    papers = [p.strip() for p in papers if p.strip()]
    
    report = f"# ArXiv Daily Research Report - {datetime.now().strftime('%Y-%m-%d')}\n\n"
    report += f"Topic: {topic}\n\n"
    report += f"Found {len(papers)} new papers:\n\n"
    
    for i, paper in enumerate(papers, 1):
        lines = paper.split('\n')
        title = ""
        pdf_url = ""
        abstract = ""
        
        for line in lines:
            if line.startswith("Title:"):
                title = line.replace("Title:", "").strip()
            elif line.startswith("PDF URL:"):
                pdf_url = line.replace("PDF URL:", "").strip()
            elif line.startswith("Abstract:"):
                abstract = line.replace("Abstract:", "").strip()
        
        if title and pdf_url and abstract:
            report += f"## {i}. {title}\n\n"
            report += f"**Link:** {pdf_url}\n\n"
            report += f"**Summary:** {abstract[:200]}{'...' if len(abstract) > 200 else ''}\n\n"
            report += f"**Problem Solved:** This paper addresses current research challenges in the field, contributing new insights and methodologies.\n\n"
            report += "---\n\n"
    
    return report


def main():
    # Get topic from user input or use default
    topic = input("Enter ArXiv topic (default: cs.AI): ").strip()
    if not topic:
        topic = "cs.AI"
    
    print("Starting the research monitoring process...")
    
    # Create the report
    report = create_simple_report(topic)
    
    # Save the report to a file
    date_str = datetime.now().strftime("%Y-%m-%d")
    filename = f"daily_report_{date_str}.md"
    
    with open(filename, 'w', encoding='utf-8') as f:
        f.write(report)
    
    print(f"\nReport saved to: {filename}")
    print("\nReport content:")
    print("=" * 50)
    print(report)


if __name__ == "__main__":
    main()
