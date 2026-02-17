import os
from datetime import datetime
from crewai import Agent, Task, Crew, Process
from tools import ArxivSearchTool


def main():
    # Get topic from user input or use default
    topic = input("Enter ArXiv topic (default: cs.AI): ").strip()
    if not topic:
        topic = "cs.AI"
    
    print(f"Searching for papers in topic: {topic}")
    
    # Initialize custom tool
    arxiv_tool = ArxivSearchTool()
    
    # Create agents
    research_monitor = Agent(
        role="Diligent researcher monitoring the latest ArXiv submissions",
        goal=f"Find and retrieve new research papers from ArXiv in the {topic} category from the last 24 hours",
        backstory="""You are a dedicated research assistant who specializes in monitoring academic publications.
        Your expertise lies in quickly identifying relevant and recent research papers that could be valuable 
        to researchers. You are thorough, efficient, and always up-to-date with the latest publications.""",
        tools=[arxiv_tool],
        verbose=True,
        allow_delegation=False
    )
    
    research_analyst = Agent(
        role="Expert at synthesizing academic papers into actionable insights",
        goal="Analyze and summarize research papers to provide clear, concise insights",
        backstory="""You are an experienced research analyst with a deep understanding of academic writing 
        and the ability to distill complex research into accessible summaries. You excel at identifying 
        the key contributions, problems solved, and potential impact of research papers.""",
        tools=[],
        verbose=True,
        allow_delegation=False
    )
    
    # Create tasks
    fetch_task = Task(
        description=f"""Search for new ArXiv papers in the {topic} category from the last 24 hours.
        Use the ArxivSearchTool to find papers and return the complete information including titles,
        PDF URLs, and abstracts for all papers found.""",
        expected_output="Detailed information about new papers including titles, URLs, and abstracts, or 'No new papers found.'",
        agent=research_monitor
    )
    
    analysis_task = Task(
        description="""Analyze the research papers found and create a comprehensive Markdown report.
        For each paper, strictly follow this format:
        
        Title: [Paper Title]
        Link: [PDF URL]
        Summary: [2-sentence summary]
        Problem Solved: [Specific gap or issue the paper addresses]
        
        If no papers were found, return a simple message indicating no new papers were found.""",
        expected_output="A well-formatted Markdown report with detailed analysis of each paper following the specified format",
        agent=research_analyst
    )
    
    # Create and execute crew
    crew = Crew(
        agents=[research_monitor, research_analyst],
        tasks=[fetch_task, analysis_task],
        process=Process.sequential,
        verbose=True
    )
    
    print("Starting the research monitoring process...")
    result = crew.kickoff()
    
    # Save the report to a file
    date_str = datetime.now().strftime("%Y-%m-%d")
    filename = f"daily_report_{date_str}.md"
    
    with open(filename, 'w', encoding='utf-8') as f:
        f.write(f"# ArXiv Daily Research Report - {date_str}\n\n")
        f.write(f"Topic: {topic}\n\n")
        f.write(result)
    
    print(f"\nReport saved to: {filename}")
    print("\nReport content:")
    print("=" * 50)
    print(result)


if __name__ == "__main__":
    main()
