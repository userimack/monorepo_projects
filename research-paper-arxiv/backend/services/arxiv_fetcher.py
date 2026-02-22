import aiohttp
import asyncio
import xml.etree.ElementTree as ET
from typing import List, Dict, Optional
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class ArxivFetcher:
    BASE_URL = "http://export.arxiv.org/api/query"
    
    def __init__(self):
        self.session: Optional[aiohttp.ClientSession] = None
    
    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    async def fetch_papers(
        self,
        query: Optional[str] = None,
        categories: Optional[List[str]] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        max_results: int = 100,
        start: int = 0
    ) -> List[Dict]:
        if not self.session:
            self.session = aiohttp.ClientSession()
        
        search_query = self._build_query(query, categories, date_from, date_to)
        
        params = {
            "search_query": search_query,
            "start": start,
            "max_results": min(max_results, 1000),
            "sortBy": "submittedDate",
            "sortOrder": "descending"
        }
        
        try:
            async with self.session.get(self.BASE_URL, params=params) as resp:
                if resp.status == 429:
                    logger.warning("Rate limited by arXiv API, waiting 5 seconds")
                    await asyncio.sleep(5)
                    return await self.fetch_papers(query, categories, date_from, date_to, max_results, start)
                
                resp.raise_for_status()
                xml_data = await resp.text()
                papers = self._parse_response(xml_data)
                
                logger.info(f"Fetched {len(papers)} papers from arXiv")
                return papers
                
        except Exception as e:
            logger.error(f"Error fetching papers from arXiv: {e}")
            raise
    
    async def fetch_by_ids(self, arxiv_ids: List[str]) -> List[Dict]:
        if not arxiv_ids:
            return []
        
        id_list = ",".join(arxiv_ids)
        params = {
            "id_list": id_list,
            "max_results": len(arxiv_ids)
        }
        
        if not self.session:
            self.session = aiohttp.ClientSession()
        
        try:
            async with self.session.get(self.BASE_URL, params=params) as resp:
                resp.raise_for_status()
                xml_data = await resp.text()
                return self._parse_response(xml_data)
        except Exception as e:
            logger.error(f"Error fetching papers by IDs: {e}")
            raise
    
    async def fetch_daily_updates(self, date: datetime) -> List[Dict]:
        date_str = date.strftime('%Y%m%d')
        query = f"submittedDate:[{date_str}0000 TO {date_str}2359]"
        
        all_papers = []
        start = 0
        batch_size = 1000
        
        while True:
            papers = await self.fetch_papers(
                query=query,
                max_results=batch_size,
                start=start
            )
            
            if not papers:
                break
            
            all_papers.extend(papers)
            start += batch_size
            
            if len(papers) < batch_size:
                break
            
            await asyncio.sleep(3)
        
        return all_papers
    
    def _build_query(
        self,
        query: Optional[str],
        categories: Optional[List[str]],
        date_from: Optional[str],
        date_to: Optional[str]
    ) -> str:
        parts = []
        
        if query:
            parts.append(f"all:{query}")
        
        if categories:
            cat_query = " OR ".join([f"cat:{cat}" for cat in categories])
            parts.append(f"({cat_query})")
        
        if date_from and date_to:
            parts.append(f"submittedDate:[{date_from} TO {date_to}]")
        
        return " AND ".join(parts) if parts else "all:*"
    
    def _parse_response(self, xml_data: str) -> List[Dict]:
        root = ET.fromstring(xml_data)
        ns = {
            'atom': 'http://www.w3.org/2005/Atom',
            'arxiv': 'http://arxiv.org/schemas/atom'
        }
        
        papers = []
        for entry in root.findall('atom:entry', ns):
            try:
                arxiv_id_elem = entry.find('atom:id', ns)
                if arxiv_id_elem is None:
                    continue
                
                arxiv_id = arxiv_id_elem.text.split('/abs/')[-1]
                
                title_elem = entry.find('atom:title', ns)
                title = title_elem.text.strip() if title_elem is not None else ""
                
                abstract_elem = entry.find('atom:summary', ns)
                abstract = abstract_elem.text.strip() if abstract_elem is not None else ""
                
                published_elem = entry.find('atom:published', ns)
                published = published_elem.text if published_elem is not None else None
                
                updated_elem = entry.find('atom:updated', ns)
                updated = updated_elem.text if updated_elem is not None else None
                
                authors = []
                for author in entry.findall('atom:author', ns):
                    name_elem = author.find('atom:name', ns)
                    if name_elem is not None:
                        authors.append(name_elem.text)
                
                categories = []
                for cat in entry.findall('atom:category', ns):
                    term = cat.get('term')
                    if term:
                        categories.append(term)
                
                pdf_url = None
                for link in entry.findall('atom:link', ns):
                    if link.get('title') == 'pdf':
                        pdf_url = link.get('href')
                        break
                
                doi_elem = entry.find('arxiv:doi', ns)
                doi = doi_elem.text if doi_elem is not None else None
                
                paper = {
                    'arxiv_id': arxiv_id,
                    'title': title,
                    'abstract': abstract,
                    'published_date': published,
                    'updated_date': updated,
                    'authors': authors,
                    'categories': categories,
                    'primary_category': categories[0] if categories else None,
                    'pdf_url': pdf_url,
                    'doi': doi
                }
                
                papers.append(paper)
                
            except Exception as e:
                logger.error(f"Error parsing paper entry: {e}")
                continue
        
        return papers
