import json
import os
from typing import List, Dict, Optional
from datetime import datetime


class JsonPaperRepository:
    """Repository for managing research papers stored in JSON format"""
    
    def __init__(self, file_path: str = "data/papers.json"):
        self.file_path = file_path
        self._ensure_file_exists()
    
    def _ensure_file_exists(self):
        """Ensure the data directory and file exist"""
        os.makedirs(os.path.dirname(self.file_path), exist_ok=True)
        if not os.path.exists(self.file_path):
            self._write_papers([])
    
    def _read_papers(self) -> List[Dict]:
        """Read papers from JSON file"""
        try:
            with open(self.file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            return []
    
    def _write_papers(self, papers: List[Dict]):
        """Write papers to JSON file"""
        with open(self.file_path, 'w', encoding='utf-8') as f:
            json.dump(papers, f, indent=2, ensure_ascii=False)
    
    def get_all(self) -> List[Dict]:
        """Get all papers"""
        return self._read_papers()
    
    def add_paper(self, paper: Dict):
        """Add a single paper"""
        papers = self._read_papers()
        
        # Check if paper already exists (by link)
        if not any(p.get('link') == paper.get('link') for p in papers):
            papers.append(paper)
            self._write_papers(papers)
    
    def add_papers(self, new_papers: List[Dict]):
        """Add multiple papers"""
        papers = self._read_papers()
        existing_links = {p.get('link') for p in papers}
        
        # Add only new papers
        for paper in new_papers:
            if paper.get('link') not in existing_links:
                papers.append(paper)
                existing_links.add(paper.get('link'))
        
        self._write_papers(papers)
    
    def update_paper(self, link: str, updates: Dict):
        """Update a paper by its link"""
        papers = self._read_papers()
        
        for paper in papers:
            if paper.get('link') == link:
                paper.update(updates)
                break
        
        self._write_papers(papers)
    
    def clear_all(self):
        """Clear all papers"""
        self._write_papers([])
    
    def get_by_category(self, category: str) -> List[Dict]:
        """Get papers by category"""
        papers = self._read_papers()
        return [p for p in papers if p.get('category') == category]
    
    def get_analyzed(self) -> List[Dict]:
        """Get papers that have been analyzed by AI"""
        papers = self._read_papers()
        return [p for p in papers if p.get('ai_summary')]
    
    def get_pending_analysis(self) -> List[Dict]:
        """Get papers pending AI analysis"""
        papers = self._read_papers()
        return [p for p in papers if not p.get('ai_summary')]
