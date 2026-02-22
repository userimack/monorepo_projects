from typing import List, Dict, Optional
import numpy as np
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
import logging

logger = logging.getLogger(__name__)

class SemanticSearchService:
    """
    Enhanced search service combining vector similarity, text search, and filters.
    Provides semantic search capabilities using embeddings.
    """
    
    def __init__(
        self,
        db: AsyncSession,
        vector_store,
        embedding_service,
        es_client=None
    ):
        self.db = db
        self.vector_store = vector_store
        self.embedding_service = embedding_service
        self.es = es_client
    
    async def semantic_search(
        self,
        query: str,
        limit: int = 20,
        offset: int = 0,
        categories: Optional[List[str]] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        min_similarity: float = 0.7
    ) -> Dict:
        """
        Perform semantic search using vector embeddings.
        
        Args:
            query: Search query text
            limit: Maximum results
            offset: Pagination offset
            categories: Filter by categories
            date_from: Filter papers from date
            date_to: Filter papers to date
            min_similarity: Minimum similarity score
        
        Returns:
            Dictionary with results and metadata
        """
        # Generate query embedding
        query_embedding = self.embedding_service.generate_embedding(query)
        
        # Build filters
        filters = {}
        if categories:
            filters['categories'] = categories
        
        # Search in vector store
        vector_results = self.vector_store.search_similar_papers(
            query_embedding=query_embedding,
            limit=limit * 2,  # Get more to account for filtering
            score_threshold=min_similarity,
            filters=filters
        )
        
        if not vector_results:
            return {
                "papers": [],
                "total": 0,
                "query": query,
                "search_type": "semantic"
            }
        
        # Get paper details from database
        paper_ids = [r['paper_id'] for r in vector_results]
        
        query_sql = """
            SELECT id, arxiv_id, title, abstract, published_date,
                   categories, primary_category, created_at
            FROM papers
            WHERE id = ANY(:paper_ids)
        """
        
        if date_from:
            query_sql += " AND published_date >= :date_from"
        if date_to:
            query_sql += " AND published_date <= :date_to"
        
        params = {"paper_ids": paper_ids}
        if date_from:
            params["date_from"] = date_from
        if date_to:
            params["date_to"] = date_to
        
        result = await self.db.execute(text(query_sql), params)
        papers = [dict(row._mapping) for row in result.fetchall()]
        
        # Merge with similarity scores
        score_map = {r['paper_id']: r['score'] for r in vector_results}
        for paper in papers:
            paper['similarity_score'] = score_map.get(str(paper['id']), 0.0)
        
        # Sort by similarity score
        papers.sort(key=lambda x: x['similarity_score'], reverse=True)
        
        # Apply pagination
        total = len(papers)
        papers = papers[offset:offset + limit]
        
        return {
            "papers": papers,
            "total": total,
            "query": query,
            "search_type": "semantic",
            "min_similarity": min_similarity
        }
    
    async def hybrid_search(
        self,
        query: str,
        limit: int = 20,
        semantic_weight: float = 0.7,
        text_weight: float = 0.3,
        **kwargs
    ) -> Dict:
        """
        Hybrid search combining semantic and text-based search.
        
        Args:
            query: Search query
            limit: Maximum results
            semantic_weight: Weight for semantic search (0-1)
            text_weight: Weight for text search (0-1)
            **kwargs: Additional filters
        
        Returns:
            Combined search results
        """
        # Normalize weights
        total_weight = semantic_weight + text_weight
        semantic_weight /= total_weight
        text_weight /= total_weight
        
        # Perform semantic search
        semantic_results = await self.semantic_search(
            query=query,
            limit=limit * 2,
            **kwargs
        )
        
        # Perform text search
        text_results = await self._text_search(
            query=query,
            limit=limit * 2,
            **kwargs
        )
        
        # Combine and re-rank results
        combined_scores = {}
        
        for paper in semantic_results['papers']:
            paper_id = str(paper['id'])
            score = paper.get('similarity_score', 0) * semantic_weight
            combined_scores[paper_id] = {
                'paper': paper,
                'score': score
            }
        
        for paper in text_results['papers']:
            paper_id = str(paper['id'])
            text_score = paper.get('text_score', 0) * text_weight
            
            if paper_id in combined_scores:
                combined_scores[paper_id]['score'] += text_score
            else:
                combined_scores[paper_id] = {
                    'paper': paper,
                    'score': text_score
                }
        
        # Sort by combined score
        ranked_results = sorted(
            combined_scores.values(),
            key=lambda x: x['score'],
            reverse=True
        )[:limit]
        
        papers = [r['paper'] for r in ranked_results]
        for i, paper in enumerate(papers):
            paper['hybrid_score'] = ranked_results[i]['score']
        
        return {
            "papers": papers,
            "total": len(papers),
            "query": query,
            "search_type": "hybrid",
            "semantic_weight": semantic_weight,
            "text_weight": text_weight
        }
    
    async def _text_search(
        self,
        query: str,
        limit: int = 20,
        **kwargs
    ) -> Dict:
        """Perform traditional text-based search"""
        query_sql = """
            SELECT id, arxiv_id, title, abstract, published_date,
                   categories, primary_category, created_at,
                   ts_rank(to_tsvector('english', title || ' ' || COALESCE(abstract, '')),
                          plainto_tsquery('english', :query)) as text_score
            FROM papers
            WHERE to_tsvector('english', title || ' ' || COALESCE(abstract, '')) 
                  @@ plainto_tsquery('english', :query)
            ORDER BY text_score DESC
            LIMIT :limit
        """
        
        result = await self.db.execute(
            text(query_sql),
            {"query": query, "limit": limit}
        )
        papers = [dict(row._mapping) for row in result.fetchall()]
        
        return {
            "papers": papers,
            "total": len(papers),
            "query": query,
            "search_type": "text"
        }
    
    async def find_similar_papers(
        self,
        paper_id: str,
        limit: int = 10,
        min_similarity: float = 0.7
    ) -> List[Dict]:
        """
        Find papers similar to a given paper.
        
        Args:
            paper_id: Source paper ID
            limit: Maximum similar papers to return
            min_similarity: Minimum similarity threshold
        
        Returns:
            List of similar papers with scores
        """
        # Get paper embedding
        paper_embedding = self.vector_store.get_paper_embedding(paper_id)
        
        if paper_embedding is None:
            logger.warning(f"No embedding found for paper: {paper_id}")
            return []
        
        # Search for similar papers
        results = self.vector_store.search_similar_papers(
            query_embedding=paper_embedding,
            limit=limit + 1,  # +1 to exclude the query paper itself
            score_threshold=min_similarity
        )
        
        # Filter out the query paper
        results = [r for r in results if r['paper_id'] != paper_id][:limit]
        
        return results
    
    async def recommend_papers(
        self,
        user_liked_papers: List[str],
        user_disliked_papers: Optional[List[str]] = None,
        limit: int = 10
    ) -> List[Dict]:
        """
        Recommend papers based on user preferences.
        
        Args:
            user_liked_papers: List of paper IDs the user liked
            user_disliked_papers: List of paper IDs the user disliked
            limit: Number of recommendations
        
        Returns:
            List of recommended papers
        """
        return self.vector_store.recommend_papers(
            positive_paper_ids=user_liked_papers,
            negative_paper_ids=user_disliked_papers,
            limit=limit
        )
    
    async def search_by_concept(
        self,
        concept: str,
        limit: int = 20,
        **kwargs
    ) -> Dict:
        """
        Search papers by concept.
        
        Args:
            concept: Concept to search for
            limit: Maximum results
            **kwargs: Additional filters
        
        Returns:
            Papers related to the concept
        """
        # Generate embedding for concept
        concept_embedding = self.embedding_service.generate_embedding(concept)
        
        # Search papers
        results = self.vector_store.search_similar_papers(
            query_embedding=concept_embedding,
            limit=limit,
            score_threshold=0.75
        )
        
        return {
            "papers": results,
            "total": len(results),
            "concept": concept,
            "search_type": "concept"
        }
    
    async def explore_research_area(
        self,
        seed_papers: List[str],
        depth: int = 2,
        breadth: int = 5
    ) -> Dict:
        """
        Explore a research area starting from seed papers.
        
        Args:
            seed_papers: Initial paper IDs
            depth: How many hops to explore
            breadth: How many similar papers per hop
        
        Returns:
            Graph of related papers
        """
        explored = set(seed_papers)
        current_level = seed_papers
        all_papers = []
        edges = []
        
        for level in range(depth):
            next_level = []
            
            for paper_id in current_level:
                similar = await self.find_similar_papers(
                    paper_id=paper_id,
                    limit=breadth,
                    min_similarity=0.75
                )
                
                for sim_paper in similar:
                    sim_id = sim_paper['paper_id']
                    if sim_id not in explored:
                        explored.add(sim_id)
                        next_level.append(sim_id)
                        all_papers.append(sim_paper)
                        edges.append({
                            "source": paper_id,
                            "target": sim_id,
                            "similarity": sim_paper['score']
                        })
            
            current_level = next_level
            if not current_level:
                break
        
        return {
            "papers": all_papers,
            "edges": edges,
            "num_papers": len(all_papers),
            "num_edges": len(edges),
            "depth_explored": level + 1
        }
