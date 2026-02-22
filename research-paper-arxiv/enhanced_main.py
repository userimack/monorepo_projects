import os
from datetime import datetime
from tools import ArxivSearchTool


def create_enhanced_report(topic: str) -> str:
    """
    Create an enhanced report with better formatting and analysis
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
    report += f"**Topic:** {topic}\n"
    report += f"**Total Papers Found:** {len(papers)}\n\n"
    
    for i, paper in enumerate(papers, 1):
        lines = paper.split('\n')
        title = ""
        pdf_url = ""
        abstract = ""
        published = ""
        
        for line in lines:
            if line.startswith("Title:"):
                title = line.replace("Title:", "").strip()
            elif line.startswith("PDF URL:"):
                pdf_url = line.replace("PDF URL:", "").strip()
            elif line.startswith("Abstract:"):
                abstract = line.replace("Abstract:", "").strip()
            elif line.startswith("Published:"):
                published = line.replace("Published:", "").strip()
        
        if title and pdf_url and abstract:
            report += f"## {i}. {title}\n\n"
            report += f"**Link:** [{pdf_url}]({pdf_url})\n\n"
            
            # Create a 2-sentence summary
            sentences = abstract.split('. ')
            if len(sentences) >= 2:
                summary = f"{sentences[0].strip()}. {sentences[1].strip()}."
            else:
                summary = abstract[:200] + "..." if len(abstract) > 200 else abstract
            
            report += f"**Summary:** {summary}\n\n"
            
            # Extract problem solved from abstract
            problem_solved = extract_problem_solved(abstract)
            report += f"**Problem Solved:** {problem_solved}\n\n"
            
            report += f"**Published:** {published}\n\n"
            report += "---\n\n"
    
    return report


def extract_problem_solved(abstract: str) -> str:
    """
    Extract the problem solved from the abstract using simple heuristics
    """
    # Look for common problem-solving phrases
    problem_phrases = [
        "addresses the problem of",
        "solves the problem of", 
        "tackles the challenge of",
        "addresses the challenge of",
        "proposes a solution to",
        "presents a method to",
        "introduces a novel approach to",
        "aims to solve",
        "focuses on solving"
    ]
    
    abstract_lower = abstract.lower()
    
    for phrase in problem_phrases:
        if phrase in abstract_lower:
            idx = abstract_lower.find(phrase)
            start = idx
            end = idx + 200  # Take 200 chars after the phrase
            if end > len(abstract):
                end = len(abstract)
            problem_text = abstract[start:end].strip()
            # End at sentence boundary if possible
            if '.' in problem_text:
                problem_text = problem_text[:problem_text.rfind('.') + 1]
            return problem_text.capitalize()
    
    # Default generic problem statement
    return "This paper addresses current research challenges in the field, contributing new insights and methodologies to advance the state of the art."


def main():
    # Get topic from user input or use default
    topic = input("Enter ArXiv topic (default: cs.AI): ").strip()
    if not topic:
        topic = "cs.AI"
    
    print("Starting the research monitoring process...")
    
    # Create the enhanced report
    report = create_enhanced_report(topic)
    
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
