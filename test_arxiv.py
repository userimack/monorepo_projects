import arxiv
from datetime import datetime, timedelta


def test_arxiv_search(topic="cs.AI"):
    """Test function to search ArXiv papers"""
    try:
        # Calculate the date 24 hours ago
        now = datetime.now()
        yesterday = now - timedelta(days=1)
        
        print(f"Searching for papers in topic: {topic}")
        print(f"Looking for papers since: {yesterday}")
        
        # Create search query
        search = arxiv.Search(
            query=topic,
            sort_by=arxiv.SortCriterion.SubmittedDate,
            sort_order=arxiv.SortOrder.Descending,
            max_results=10
        )
        
        papers_found = []
        
        for result in search.results():
            # Check if paper was published in the last 24 hours
            if result.published.date() >= yesterday.date():
                paper_info = {
                    'title': result.title,
                    'pdf_url': result.pdf_url,
                    'abstract': result.summary,
                    'published': result.published
                }
                papers_found.append(paper_info)
        
        if papers_found:
            print(f"\nFound {len(papers_found)} new papers:")
            for i, paper in enumerate(papers_found, 1):
                print(f"\n{i}. {paper['title']}")
                print(f"   Published: {paper['published']}")
                print(f"   PDF: {paper['pdf_url']}")
                print(f"   Abstract: {paper['abstract'][:200]}...")
        else:
            print("No new papers found in the last 24 hours.")
            
    except Exception as e:
        print(f"Error searching ArXiv: {str(e)}")


if __name__ == "__main__":
    test_arxiv_search()
