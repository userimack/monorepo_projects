import argparse
import time
from datetime import datetime
from tools import ArxivSearchTool
from src.infrastructure.repository import JsonPaperRepository

# All ArXiv categories from categories.md
ALL_CATEGORIES = {
    "Computer Science": [
        "cs.AI", "cs.AR", "cs.CC", "cs.CE", "cs.CG", "cs.CL", "cs.CR", "cs.CV",
        "cs.CY", "cs.DB", "cs.DC", "cs.DL", "cs.DM", "cs.DS", "cs.ET", "cs.FL",
        "cs.GL", "cs.GR", "cs.GT", "cs.HC", "cs.IR", "cs.IT", "cs.LG", "cs.LO",
        "cs.MA", "cs.MM", "cs.MS", "cs.NI", "cs.OH", "cs.OS", "cs.PF", "cs.PL",
        "cs.RO", "cs.SC", "cs.SD", "cs.SE", "cs.SI", "cs.SY"
    ],
    "Economics": [
        "econ.EM", "econ.GN", "econ.TH"
    ],
    "Electrical Engineering": [
        "eess.AS", "eess.IV", "eess.SP", "eess.SY"
    ],
    "Mathematics": [
        "math.AC", "math.AG", "math.AP", "math.AT", "math.CA", "math.CO",
        "math.CT", "math.CV", "math.DG", "math.DS", "math.FA", "math.GM",
        "math.GN", "math.GR", "math.GT", "math.HO", "math.IT", "math.KT",
        "math.LO", "math.MG", "math.MP", "math.NA", "math.NT", "math.OA",
        "math.OC", "math.PR", "math.QA", "math.RA"
    ],
    "Statistics": [
        "stat.AP", "stat.CO", "stat.ME", "stat.ML", "stat.OT", "stat.TH"
    ],
    "Physics": [
        "astro-ph", "cond-mat", "gr-qc", "hep-ex", "hep-lat", "hep-ph",
        "hep-th", "math-ph", "nlin", "nucl-ex", "nucl-th", "physics",
        "quant-ph"
    ],
    "Quantitative Biology": [
        "q-bio.BM", "q-bio.CB", "q-bio.GN", "q-bio.MN", "q-bio.NC",
        "q-bio.OT", "q-bio.PE", "q-bio.QM", "q-bio.SC", "q-bio.TO"
    ],
    "Quantitative Finance": [
        "q-fin.CP", "q-fin.EC", "q-fin.GN", "q-fin.MF", "q-fin.PM",
        "q-fin.PR", "q-fin.RM", "q-fin.ST", "q-fin.TR"
    ]
}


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
            paper['authors'] = []
            paper['category'] = ""
            paper['ai_summary'] = None
            paper['problem_solved'] = None
            papers.append(paper)
    
    return papers


def fetch_papers_by_domain(domain: str, categories: list, days: int = 1, delay: float = 2.0):
    """Fetch papers for a specific domain"""
    print(f"\n{'='*60}")
    print(f"📚 Fetching {domain} Papers")
    print(f"{'='*60}")
    
    arxiv_tool = ArxivSearchTool()
    repo = JsonPaperRepository()
    
    domain_papers = []
    
    for i, topic in enumerate(categories, 1):
        print(f"\n[{i}/{len(categories)}] 🔍 Searching {topic}...")
        
        try:
            papers_text = arxiv_tool.run(topic)
            
            if "No new papers found" not in papers_text:
                papers = parse_paper_data(papers_text)
                
                # Add category to each paper
                for paper in papers:
                    paper['category'] = topic
                
                domain_papers.extend(papers)
                print(f"    ✅ Found {len(papers)} papers")
            else:
                print(f"    ⚠️  No new papers")
            
            # Rate limiting - be respectful to ArXiv API
            if i < len(categories):
                time.sleep(delay)
                
        except Exception as e:
            print(f"    ❌ Error: {str(e)}")
            continue
    
    if domain_papers:
        repo.add_papers(domain_papers)
        print(f"\n💾 Saved {len(domain_papers)} {domain} papers to database")
    
    return len(domain_papers)


def fetch_all_categories(days: int = 1, delay: float = 2.0, domains: list = None):
    """Fetch papers from all categories"""
    print("\n" + "="*60)
    print("🚀 ArXiv Multi-Category Paper Fetcher")
    print("="*60)
    print(f"📅 Looking back: {days} day(s)")
    print(f"⏱️  Rate limit delay: {delay}s between requests")
    
    repo = JsonPaperRepository()
    initial_count = len(repo.get_all())
    print(f"📊 Current papers in database: {initial_count}")
    
    # Filter domains if specified
    categories_to_fetch = ALL_CATEGORIES
    if domains:
        categories_to_fetch = {k: v for k, v in ALL_CATEGORIES.items() if k in domains}
    
    total_fetched = 0
    domain_stats = {}
    
    start_time = time.time()
    
    for domain, categories in categories_to_fetch.items():
        count = fetch_papers_by_domain(domain, categories, days, delay)
        domain_stats[domain] = count
        total_fetched += count
    
    elapsed_time = time.time() - start_time
    
    # Final summary
    print("\n" + "="*60)
    print("📊 FETCH SUMMARY")
    print("="*60)
    
    for domain, count in domain_stats.items():
        print(f"  {domain:30s}: {count:4d} papers")
    
    print(f"\n  {'Total Fetched':30s}: {total_fetched:4d} papers")
    
    final_count = len(repo.get_all())
    new_papers = final_count - initial_count
    
    print(f"  {'New Papers Added':30s}: {new_papers:4d} papers")
    print(f"  {'Total in Database':30s}: {final_count:4d} papers")
    print(f"  {'Time Elapsed':30s}: {elapsed_time/60:.1f} minutes")
    
    print("\n✅ Research report ready!")
    print("="*60)


def main():
    parser = argparse.ArgumentParser(
        description='Fetch ArXiv papers from multiple categories',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Fetch from all categories (takes ~30-40 minutes)
  python fetch_all_categories.py --all
  
  # Fetch only Computer Science papers
  python fetch_all_categories.py --domains "Computer Science"
  
  # Fetch CS and Math papers with custom delay
  python fetch_all_categories.py --domains "Computer Science" "Mathematics" --delay 3
  
  # Fetch last 3 days of papers
  python fetch_all_categories.py --domains "Computer Science" --days 3
        """
    )
    
    parser.add_argument('--all', action='store_true',
                        help='Fetch from all categories (default if no domains specified)')
    parser.add_argument('--domains', nargs='+',
                        choices=list(ALL_CATEGORIES.keys()),
                        help='Specific domains to fetch')
    parser.add_argument('--days', type=int, default=1,
                        help='Number of days to look back (default: 1)')
    parser.add_argument('--delay', type=float, default=2.0,
                        help='Delay between requests in seconds (default: 2.0)')
    
    args = parser.parse_args()
    
    # Determine which domains to fetch
    domains = None
    if args.domains:
        domains = args.domains
    elif not args.all:
        # If neither --all nor --domains specified, show help
        parser.print_help()
        print("\n⚠️  Please specify --all or --domains")
        return
    
    fetch_all_categories(args.days, args.delay, domains)


if __name__ == "__main__":
    main()
