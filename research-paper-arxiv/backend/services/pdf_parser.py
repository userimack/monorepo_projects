import fitz
import re
from typing import Dict, List, Optional, Tuple
from pathlib import Path
import logging
from io import BytesIO

logger = logging.getLogger(__name__)

class PDFParser:
    def __init__(self):
        self.section_patterns = {
            'abstract': re.compile(r'^abstract\s*$', re.IGNORECASE),
            'introduction': re.compile(r'^(?:\d+\.?\s*)?introduction\s*$', re.IGNORECASE),
            'related_work': re.compile(r'^(?:\d+\.?\s*)?(?:related work|background|literature review)\s*$', re.IGNORECASE),
            'methodology': re.compile(r'^(?:\d+\.?\s*)?(?:method(?:ology)?|approach|model)\s*$', re.IGNORECASE),
            'experiments': re.compile(r'^(?:\d+\.?\s*)?(?:experiment(?:s|al results)?|evaluation|results)\s*$', re.IGNORECASE),
            'discussion': re.compile(r'^(?:\d+\.?\s*)?discussion\s*$', re.IGNORECASE),
            'conclusion': re.compile(r'^(?:\d+\.?\s*)?conclusion(?:s)?\s*$', re.IGNORECASE),
            'references': re.compile(r'^(?:\d+\.?\s*)?(?:references|bibliography)\s*$', re.IGNORECASE),
        }
    
    async def parse_pdf_file(self, file_path: str) -> Dict:
        try:
            doc = fitz.open(file_path)
            return await self._parse_document(doc)
        except Exception as e:
            logger.error(f"Error parsing PDF file {file_path}: {e}")
            raise
        finally:
            if 'doc' in locals():
                doc.close()
    
    async def parse_pdf_bytes(self, pdf_bytes: bytes) -> Dict:
        try:
            doc = fitz.open(stream=BytesIO(pdf_bytes), filetype="pdf")
            return await self._parse_document(doc)
        except Exception as e:
            logger.error(f"Error parsing PDF bytes: {e}")
            raise
        finally:
            if 'doc' in locals():
                doc.close()
    
    async def _parse_document(self, doc: fitz.Document) -> Dict:
        metadata = self._extract_metadata(doc)
        full_text = self._extract_text(doc)
        sections = self._extract_sections(full_text)
        tables = self._extract_tables(doc)
        figures = self._extract_figures(doc)
        
        return {
            'metadata': metadata,
            'full_text': full_text,
            'sections': sections,
            'tables': tables,
            'figures': figures,
            'num_pages': doc.page_count,
            'word_count': len(full_text.split())
        }
    
    def _extract_metadata(self, doc: fitz.Document) -> Dict:
        metadata = doc.metadata or {}
        return {
            'title': metadata.get('title', ''),
            'author': metadata.get('author', ''),
            'subject': metadata.get('subject', ''),
            'keywords': metadata.get('keywords', ''),
            'creator': metadata.get('creator', ''),
            'producer': metadata.get('producer', ''),
            'creation_date': metadata.get('creationDate', ''),
            'modification_date': metadata.get('modDate', '')
        }
    
    def _extract_text(self, doc: fitz.Document) -> str:
        text_parts = []
        
        for page_num in range(doc.page_count):
            page = doc[page_num]
            
            blocks = page.get_text("blocks")
            blocks = sorted(blocks, key=lambda b: (b[1], b[0]))
            
            page_text = []
            for block in blocks:
                if block[6] == 0:
                    text = block[4].strip()
                    if text:
                        page_text.append(text)
            
            if page_text:
                text_parts.append('\n'.join(page_text))
        
        full_text = '\n\n'.join(text_parts)
        full_text = self._clean_text(full_text)
        
        return full_text
    
    def _clean_text(self, text: str) -> str:
        text = re.sub(r'\s+', ' ', text)
        text = re.sub(r'- ', '', text)
        text = re.sub(r'\n{3,}', '\n\n', text)
        text = text.strip()
        return text
    
    def _extract_sections(self, text: str) -> Dict[str, str]:
        lines = text.split('\n')
        sections = {}
        current_section = 'introduction'
        current_content = []
        
        for line in lines:
            line_stripped = line.strip()
            
            section_found = None
            for section_name, pattern in self.section_patterns.items():
                if pattern.match(line_stripped):
                    section_found = section_name
                    break
            
            if section_found:
                if current_content:
                    sections[current_section] = '\n'.join(current_content).strip()
                current_section = section_found
                current_content = []
            else:
                if line_stripped:
                    current_content.append(line_stripped)
        
        if current_content:
            sections[current_section] = '\n'.join(current_content).strip()
        
        return sections
    
    def _extract_tables(self, doc: fitz.Document) -> List[Dict]:
        tables = []
        
        for page_num in range(doc.page_count):
            page = doc[page_num]
            
            try:
                page_tables = page.find_tables()
                
                for table_idx, table in enumerate(page_tables):
                    if table and table.extract():
                        tables.append({
                            'page': page_num + 1,
                            'table_index': table_idx,
                            'data': table.extract(),
                            'bbox': table.bbox
                        })
            except Exception as e:
                logger.debug(f"Could not extract tables from page {page_num}: {e}")
        
        return tables
    
    def _extract_figures(self, doc: fitz.Document) -> List[Dict]:
        figures = []
        
        for page_num in range(doc.page_count):
            page = doc[page_num]
            
            image_list = page.get_images(full=True)
            
            for img_idx, img in enumerate(image_list):
                xref = img[0]
                
                try:
                    base_image = doc.extract_image(xref)
                    
                    figures.append({
                        'page': page_num + 1,
                        'image_index': img_idx,
                        'xref': xref,
                        'width': base_image['width'],
                        'height': base_image['height'],
                        'colorspace': base_image['colorspace'],
                        'ext': base_image['ext'],
                        'size': len(base_image['image'])
                    })
                except Exception as e:
                    logger.debug(f"Could not extract image {xref} from page {page_num}: {e}")
        
        return figures
    
    def extract_citations(self, text: str) -> List[str]:
        citation_patterns = [
            r'\[(\d+(?:,\s*\d+)*)\]',
            r'\(([A-Z][a-z]+(?:\s+et\s+al\.?)?,?\s+\d{4}[a-z]?)\)',
            r'\(([A-Z][a-z]+\s+and\s+[A-Z][a-z]+,?\s+\d{4})\)',
        ]
        
        citations = []
        for pattern in citation_patterns:
            matches = re.findall(pattern, text)
            citations.extend(matches)
        
        return list(set(citations))
    
    def extract_equations(self, text: str) -> List[str]:
        equation_patterns = [
            r'\$\$(.+?)\$\$',
            r'\$(.+?)\$',
            r'\\begin\{equation\}(.+?)\\end\{equation\}',
        ]
        
        equations = []
        for pattern in equation_patterns:
            matches = re.findall(pattern, text, re.DOTALL)
            equations.extend([eq.strip() for eq in matches])
        
        return equations
    
    def get_section_summary(self, sections: Dict[str, str]) -> Dict[str, int]:
        summary = {}
        for section_name, content in sections.items():
            summary[section_name] = {
                'word_count': len(content.split()),
                'char_count': len(content),
                'has_content': bool(content.strip())
            }
        return summary
