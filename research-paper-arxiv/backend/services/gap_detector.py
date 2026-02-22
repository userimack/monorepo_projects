from typing import List, Dict, Set, Tuple, Optional
import numpy as np
from collections import defaultdict
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
import logging

logger = logging.getLogger(__name__)

class GapDetector:
    """
    Service for detecting research gaps in the knowledge graph.
    Identifies unexplored connections, missing relationships, and potential research opportunities.
    """
    
    def __init__(self, db: AsyncSession, neo4j_driver, vector_store=None):
        self.db = db
        self.neo4j = neo4j_driver
        self.vector_store = vector_store
    
    async def find_concept_gaps(
        self,
        domain: Optional[str] = None,
        min_papers: int = 5
    ) -> List[Dict]:
        """
        Find gaps between frequently co-occurring concepts.
        Identifies concept pairs that appear together but lack direct research.
        
        Args:
            domain: Optional domain filter (e.g., 'cs.AI')
            min_papers: Minimum papers for concept to be considered
        
        Returns:
            List of concept gaps with metrics
        """
        query = """
            WITH concept_pairs AS (
                SELECT 
                    e1.normalized_form as concept1,
                    e2.normalized_form as concept2,
                    COUNT(DISTINCT e1.paper_id) as co_occurrence_count
                FROM extracted_entities e1
                JOIN extracted_entities e2 ON e1.paper_id = e2.paper_id
                WHERE e1.normalized_form < e2.normalized_form
                    AND e1.entity_type IN ('concepts', 'methods')
                    AND e2.entity_type IN ('concepts', 'methods')
                GROUP BY e1.normalized_form, e2.normalized_form
                HAVING COUNT(DISTINCT e1.paper_id) >= :min_papers
            ),
            direct_research AS (
                SELECT 
                    e.normalized_form as concept,
                    COUNT(DISTINCT p.id) as paper_count
                FROM extracted_entities e
                JOIN papers p ON e.paper_id = p.id
                WHERE e.entity_type IN ('concepts', 'methods')
                GROUP BY e.normalized_form
            )
            SELECT 
                cp.concept1,
                cp.concept2,
                cp.co_occurrence_count,
                COALESCE(dr1.paper_count, 0) as concept1_papers,
                COALESCE(dr2.paper_count, 0) as concept2_papers,
                cp.co_occurrence_count::float / LEAST(dr1.paper_count, dr2.paper_count) as coupling_ratio
            FROM concept_pairs cp
            LEFT JOIN direct_research dr1 ON cp.concept1 = dr1.concept
            LEFT JOIN direct_research dr2 ON cp.concept2 = dr2.concept
            WHERE cp.co_occurrence_count < LEAST(dr1.paper_count, dr2.paper_count) * 0.3
            ORDER BY coupling_ratio DESC, co_occurrence_count DESC
            LIMIT 50
        """
        
        result = await self.db.execute(
            text(query),
            {"min_papers": min_papers}
        )
        
        gaps = []
        for row in result.fetchall():
            gap = dict(row._mapping)
            gap['gap_type'] = 'concept_coupling'
            gap['opportunity_score'] = self._calculate_opportunity_score(gap)
            gaps.append(gap)
        
        return gaps
    
    async def find_methodological_gaps(
        self,
        concept: str,
        min_papers: int = 3
    ) -> List[Dict]:
        """
        Find methods that haven't been applied to a specific concept.
        
        Args:
            concept: Target concept to analyze
            min_papers: Minimum papers for method to be considered
        
        Returns:
            List of unexplored method-concept combinations
        """
        query = """
            WITH concept_papers AS (
                SELECT DISTINCT paper_id
                FROM extracted_entities
                WHERE normalized_form ILIKE :concept
                    AND entity_type = 'concepts'
            ),
            popular_methods AS (
                SELECT 
                    normalized_form as method,
                    COUNT(DISTINCT paper_id) as total_papers
                FROM extracted_entities
                WHERE entity_type = 'methods'
                GROUP BY normalized_form
                HAVING COUNT(DISTINCT paper_id) >= :min_papers
            ),
            applied_methods AS (
                SELECT DISTINCT e.normalized_form as method
                FROM extracted_entities e
                WHERE e.paper_id IN (SELECT paper_id FROM concept_papers)
                    AND e.entity_type = 'methods'
            )
            SELECT 
                pm.method,
                pm.total_papers,
                CASE WHEN am.method IS NULL THEN 0 ELSE 1 END as is_applied
            FROM popular_methods pm
            LEFT JOIN applied_methods am ON pm.method = am.method
            WHERE am.method IS NULL
            ORDER BY pm.total_papers DESC
            LIMIT 30
        """
        
        result = await self.db.execute(
            text(query),
            {"concept": f"%{concept}%", "min_papers": min_papers}
        )
        
        gaps = []
        for row in result.fetchall():
            gap = {
                'gap_type': 'methodological',
                'concept': concept,
                'method': row.method,
                'method_popularity': row.total_papers,
                'opportunity_score': min(row.total_papers / 10.0, 10.0)
            }
            gaps.append(gap)
        
        return gaps
    
    async def find_temporal_gaps(
        self,
        lookback_months: int = 24
    ) -> List[Dict]:
        """
        Find concepts that were popular but have declining research.
        Identifies potential revival opportunities.
        
        Args:
            lookback_months: Time period to analyze
        
        Returns:
            List of declining concepts with revival potential
        """
        from datetime import datetime, timedelta
        
        cutoff_date = datetime.now() - timedelta(days=lookback_months * 30)
        midpoint_date = datetime.now() - timedelta(days=lookback_months * 15)
        
        query = """
            WITH concept_timeline AS (
                SELECT 
                    e.normalized_form as concept,
                    COUNT(DISTINCT CASE 
                        WHEN p.published_date < :midpoint THEN p.id 
                    END) as early_papers,
                    COUNT(DISTINCT CASE 
                        WHEN p.published_date >= :midpoint THEN p.id 
                    END) as recent_papers
                FROM extracted_entities e
                JOIN papers p ON e.paper_id = p.id
                WHERE p.published_date >= :cutoff
                    AND e.entity_type IN ('concepts', 'methods')
                GROUP BY e.normalized_form
                HAVING COUNT(DISTINCT p.id) >= 10
            )
            SELECT 
                concept,
                early_papers,
                recent_papers,
                (early_papers - recent_papers)::float / early_papers as decline_rate
            FROM concept_timeline
            WHERE early_papers > recent_papers * 2
                AND early_papers >= 10
            ORDER BY decline_rate DESC
            LIMIT 30
        """
        
        result = await self.db.execute(
            text(query),
            {
                "cutoff": cutoff_date,
                "midpoint": midpoint_date
            }
        )
        
        gaps = []
        for row in result.fetchall():
            gap = {
                'gap_type': 'temporal_decline',
                'concept': row.concept,
                'early_papers': row.early_papers,
                'recent_papers': row.recent_papers,
                'decline_rate': float(row.decline_rate),
                'opportunity_score': float(row.decline_rate) * 10.0
            }
            gaps.append(gap)
        
        return gaps
    
    async def find_cross_domain_gaps(
        self,
        domain1: str,
        domain2: str
    ) -> List[Dict]:
        """
        Find concepts popular in one domain but unexplored in another.
        
        Args:
            domain1: First domain (e.g., 'cs.AI')
            domain2: Second domain (e.g., 'cs.CV')
        
        Returns:
            List of cross-domain transfer opportunities
        """
        query = """
            WITH domain1_concepts AS (
                SELECT 
                    e.normalized_form as concept,
                    COUNT(DISTINCT p.id) as paper_count
                FROM extracted_entities e
                JOIN papers p ON e.paper_id = p.id
                WHERE :domain1 = ANY(p.categories)
                    AND e.entity_type IN ('concepts', 'methods')
                GROUP BY e.normalized_form
                HAVING COUNT(DISTINCT p.id) >= 5
            ),
            domain2_concepts AS (
                SELECT DISTINCT e.normalized_form as concept
                FROM extracted_entities e
                JOIN papers p ON e.paper_id = p.id
                WHERE :domain2 = ANY(p.categories)
                    AND e.entity_type IN ('concepts', 'methods')
            )
            SELECT 
                d1.concept,
                d1.paper_count as domain1_papers,
                CASE WHEN d2.concept IS NULL THEN 0 ELSE 1 END as in_domain2
            FROM domain1_concepts d1
            LEFT JOIN domain2_concepts d2 ON d1.concept = d2.concept
            WHERE d2.concept IS NULL
            ORDER BY d1.paper_count DESC
            LIMIT 30
        """
        
        result = await self.db.execute(
            text(query),
            {"domain1": domain1, "domain2": domain2}
        )
        
        gaps = []
        for row in result.fetchall():
            gap = {
                'gap_type': 'cross_domain',
                'concept': row.concept,
                'source_domain': domain1,
                'target_domain': domain2,
                'source_papers': row.domain1_papers,
                'opportunity_score': min(row.domain1_papers / 5.0, 10.0)
            }
            gaps.append(gap)
        
        return gaps
    
    async def find_citation_gaps(self) -> List[Dict]:
        """
        Find highly cited papers that cite each other but lack bridging research.
        Identifies opportunities to connect established work.
        
        Returns:
            List of citation gap opportunities
        """
        query = """
            WITH paper_citations AS (
                SELECT 
                    p.id,
                    p.title,
                    p.arxiv_id,
                    COUNT(c.citing_paper_id) as citation_count
                FROM papers p
                LEFT JOIN citations c ON p.id = c.cited_paper_id
                GROUP BY p.id, p.title, p.arxiv_id
                HAVING COUNT(c.citing_paper_id) >= 10
            ),
            citation_pairs AS (
                SELECT 
                    c1.cited_paper_id as paper1_id,
                    c2.cited_paper_id as paper2_id,
                    COUNT(DISTINCT c1.citing_paper_id) as common_citers
                FROM citations c1
                JOIN citations c2 ON c1.citing_paper_id = c2.citing_paper_id
                WHERE c1.cited_paper_id < c2.cited_paper_id
                GROUP BY c1.cited_paper_id, c2.cited_paper_id
                HAVING COUNT(DISTINCT c1.citing_paper_id) >= 5
            )
            SELECT 
                p1.title as paper1_title,
                p1.arxiv_id as paper1_arxiv_id,
                p2.title as paper2_title,
                p2.arxiv_id as paper2_arxiv_id,
                cp.common_citers,
                p1.citation_count as paper1_citations,
                p2.citation_count as paper2_citations
            FROM citation_pairs cp
            JOIN paper_citations p1 ON cp.paper1_id = p1.id
            JOIN paper_citations p2 ON cp.paper2_id = p2.id
            ORDER BY cp.common_citers DESC
            LIMIT 20
        """
        
        result = await self.db.execute(text(query))
        
        gaps = []
        for row in result.fetchall():
            gap = {
                'gap_type': 'citation_bridge',
                'paper1': {
                    'title': row.paper1_title,
                    'arxiv_id': row.paper1_arxiv_id,
                    'citations': row.paper1_citations
                },
                'paper2': {
                    'title': row.paper2_title,
                    'arxiv_id': row.paper2_arxiv_id,
                    'citations': row.paper2_citations
                },
                'common_citers': row.common_citers,
                'opportunity_score': min(row.common_citers / 2.0, 10.0)
            }
            gaps.append(gap)
        
        return gaps
    
    async def find_vector_space_gaps(
        self,
        sample_size: int = 500,
        density_threshold: float = 0.3
    ) -> List[Dict]:
        """
        Find sparse regions in the embedding space.
        Identifies underexplored areas in the research landscape.
        
        Args:
            sample_size: Number of papers to sample
            density_threshold: Threshold for sparse regions
        
        Returns:
            List of sparse regions with representative papers
        """
        if not self.vector_store:
            logger.warning("Vector store not available for gap detection")
            return []
        
        try:
            # Get sample of papers from vector store
            points = self.vector_store.client.scroll(
                collection_name=self.vector_store.paper_collection,
                limit=sample_size
            )[0]
            
            if len(points) < 10:
                return []
            
            # Extract embeddings
            embeddings = np.array([point.vector for point in points])
            paper_ids = [point.id for point in points]
            
            # Calculate local density for each point
            from sklearn.neighbors import NearestNeighbors
            
            nbrs = NearestNeighbors(n_neighbors=min(20, len(embeddings)), metric='cosine')
            nbrs.fit(embeddings)
            distances, indices = nbrs.kneighbors(embeddings)
            
            # Average distance to k nearest neighbors as density measure
            densities = np.mean(distances, axis=1)
            
            # Find sparse regions (high average distance)
            threshold = np.percentile(densities, 100 * (1 - density_threshold))
            sparse_indices = np.where(densities > threshold)[0]
            
            gaps = []
            for idx in sparse_indices[:20]:  # Limit to top 20
                gap = {
                    'gap_type': 'vector_space_sparse',
                    'paper_id': paper_ids[idx],
                    'density_score': float(densities[idx]),
                    'opportunity_score': min(densities[idx] * 10, 10.0)
                }
                gaps.append(gap)
            
            return gaps
            
        except Exception as e:
            logger.error(f"Error finding vector space gaps: {e}")
            return []
    
    def _calculate_opportunity_score(self, gap: Dict) -> float:
        """
        Calculate opportunity score for a gap.
        Higher score = better research opportunity.
        
        Args:
            gap: Gap dictionary with metrics
        
        Returns:
            Score from 0-10
        """
        if gap.get('gap_type') == 'concept_coupling':
            # Score based on co-occurrence and coupling ratio
            co_occur = gap.get('co_occurrence_count', 0)
            coupling = gap.get('coupling_ratio', 0)
            
            # Normalize and combine
            co_occur_score = min(co_occur / 10.0, 5.0)
            coupling_score = coupling * 5.0
            
            return min(co_occur_score + coupling_score, 10.0)
        
        return 5.0  # Default score
    
    async def get_all_gaps(
        self,
        include_types: Optional[List[str]] = None
    ) -> Dict[str, List[Dict]]:
        """
        Get all types of research gaps.
        
        Args:
            include_types: Optional list of gap types to include
        
        Returns:
            Dictionary mapping gap type to list of gaps
        """
        all_gaps = {}
        
        gap_types = include_types or [
            'concept', 'methodological', 'temporal', 'citation', 'vector_space'
        ]
        
        if 'concept' in gap_types:
            all_gaps['concept_gaps'] = await self.find_concept_gaps()
        
        if 'temporal' in gap_types:
            all_gaps['temporal_gaps'] = await self.find_temporal_gaps()
        
        if 'citation' in gap_types:
            all_gaps['citation_gaps'] = await self.find_citation_gaps()
        
        if 'vector_space' in gap_types:
            all_gaps['vector_space_gaps'] = await self.find_vector_space_gaps()
        
        return all_gaps
