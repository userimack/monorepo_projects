import arxiv
from datetime import datetime, timedelta
from typing import Type


class ArxivSearchTool:
    """
    Custom tool for searching ArXiv papers from the last 24 hours.
    Compatible with CrewAI 0.11.2
    """
    name: str = "Arxiv Search Tool"
    description: str = "Searches for recent ArXiv papers on a specific topic from the last 24 hours."
    
    def __init__(self):
        self.name = "Arxiv Search Tool"
        self.description = "Searches for recent ArXiv papers on a specific topic from the last 24 hours."
    
    def run(self, topic: str) -> str:
        """
        Search for ArXiv papers on the given topic from the last 24 hours.
        
        Args:
            topic (str): The ArXiv topic/category to search for (e.g., "cs.AI")
            
        Returns:
            str: Formatted string containing paper information or "No new papers found."
        """
        try:
            # Calculate the date 24 hours ago
            now = datetime.now()
            yesterday = now - timedelta(days=1)
            
            # Create search query with topic and date filter
            search = arxiv.Search(
                query=topic,
                sort_by=arxiv.SortCriterion.SubmittedDate,
                sort_order=arxiv.SortOrder.Descending,
                max_results=50  # Limit to reasonable number
            )
            
            papers_found = []
            
            # Use the newer Client.results method to avoid deprecation warning
            client = arxiv.Client()
            for result in client.results(search):
                # Check if paper was published in the last 24 hours
                if result.published.date() >= yesterday.date():
                    paper_info = (
                        f"Title: {result.title}\n"
                        f"PDF URL: {result.pdf_url}\n"
                        f"Abstract: {result.summary}\n"
                        f"Published: {result.published}\n"
                        f"---\n"
                    )
                    papers_found.append(paper_info)
            
            if papers_found:
                return "\n".join(papers_found)
            else:
                return "No new papers found."
                
        except Exception as e:
            return f"Error searching ArXiv: {str(e)}"


# Example usage and testing
if __name__ == "__main__":
    tool = ArxivSearchTool()
    result = tool.run("cs.AI")
    print(result)
