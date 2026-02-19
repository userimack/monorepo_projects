from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance, VectorParams, PointStruct, Filter, 
    FieldCondition, MatchValue, SearchRequest
)
from typing import List, Dict, Optional
import numpy as np
import logging
from uuid import UUID

logger = logging.getLogger(__name__)

class VectorStore:
    """
    Service for managing vector embeddings in Qdrant.
    Handles paper embeddings, concept embeddings, and similarity search.
    """
    
    def __init__(self, qdrant_client: QdrantClient):
        self.client = qdrant_client
        self.paper_collection = "papers"
        self.concept_collection = "concepts"
        self.embedding_dim = 768  # SPECTER2 dimension
    
    async def initialize(self):
        """Initialize Qdrant collections"""
        await self._create_paper_collection()
        await self._create_concept_collection()
        logger.info("Vector store initialized")
    
    def _create_paper_collection(self):
        """Create collection for paper embeddings"""
        try:
            collections = self.client.get_collections().collections
            collection_names = [c.name for c in collections]
            
            if self.paper_collection not in collection_names:
                self.client.create_collection(
                    collection_name=self.paper_collection,
                    vectors_config=VectorParams(
                        size=self.embedding_dim,
                        distance=Distance.COSINE
                    )
                )
                logger.info(f"Created collection: {self.paper_collection}")
            else:
                logger.info(f"Collection already exists: {self.paper_collection}")
        except Exception as e:
            logger.error(f"Error creating paper collection: {e}")
            raise
    
    def _create_concept_collection(self):
        """Create collection for concept embeddings"""
        try:
            collections = self.client.get_collections().collections
            collection_names = [c.name for c in collections]
            
            if self.concept_collection not in collection_names:
                self.client.create_collection(
                    collection_name=self.concept_collection,
                    vectors_config=VectorParams(
                        size=self.embedding_dim,
                        distance=Distance.COSINE
                    )
                )
                logger.info(f"Created collection: {self.concept_collection}")
            else:
                logger.info(f"Collection already exists: {self.concept_collection}")
        except Exception as e:
            logger.error(f"Error creating concept collection: {e}")
            raise
    
    def store_paper_embedding(
        self, 
        paper_id: str, 
        embedding: np.ndarray,
        metadata: Dict
    ):
        """
        Store a paper embedding in Qdrant.
        
        Args:
            paper_id: Unique paper identifier
            embedding: Paper embedding vector
            metadata: Additional metadata (title, abstract, categories, etc.)
        """
        try:
            point = PointStruct(
                id=paper_id,
                vector=embedding.tolist(),
                payload=metadata
            )
            
            self.client.upsert(
                collection_name=self.paper_collection,
                points=[point]
            )
            logger.debug(f"Stored embedding for paper: {paper_id}")
        except Exception as e:
            logger.error(f"Error storing paper embedding: {e}")
            raise
    
    def store_paper_embeddings_batch(
        self, 
        paper_ids: List[str],
        embeddings: np.ndarray,
        metadata_list: List[Dict]
    ):
        """Store multiple paper embeddings in batch"""
        try:
            points = [
                PointStruct(
                    id=paper_id,
                    vector=embedding.tolist(),
                    payload=metadata
                )
                for paper_id, embedding, metadata in zip(paper_ids, embeddings, metadata_list)
            ]
            
            self.client.upsert(
                collection_name=self.paper_collection,
                points=points
            )
            logger.info(f"Stored {len(points)} paper embeddings in batch")
        except Exception as e:
            logger.error(f"Error storing paper embeddings batch: {e}")
            raise
    
    def search_similar_papers(
        self,
        query_embedding: np.ndarray,
        limit: int = 10,
        score_threshold: float = 0.7,
        filters: Optional[Dict] = None
    ) -> List[Dict]:
        """
        Search for similar papers using vector similarity.
        
        Args:
            query_embedding: Query vector
            limit: Maximum number of results
            score_threshold: Minimum similarity score
            filters: Optional filters (e.g., categories, date range)
        
        Returns:
            List of similar papers with scores
        """
        try:
            search_filter = None
            if filters:
                conditions = []
                
                if 'categories' in filters:
                    conditions.append(
                        FieldCondition(
                            key="categories",
                            match=MatchValue(value=filters['categories'])
                        )
                    )
                
                if conditions:
                    search_filter = Filter(must=conditions)
            
            results = self.client.search(
                collection_name=self.paper_collection,
                query_vector=query_embedding.tolist(),
                limit=limit,
                score_threshold=score_threshold,
                query_filter=search_filter
            )
            
            return [
                {
                    "paper_id": result.id,
                    "score": result.score,
                    "metadata": result.payload
                }
                for result in results
            ]
        except Exception as e:
            logger.error(f"Error searching similar papers: {e}")
            return []
    
    def search_papers_by_text(
        self,
        query_text: str,
        embedding_service,
        limit: int = 10,
        filters: Optional[Dict] = None
    ) -> List[Dict]:
        """
        Search papers by text query (generates embedding first).
        
        Args:
            query_text: Text query
            embedding_service: Service to generate query embedding
            limit: Maximum number of results
            filters: Optional filters
        
        Returns:
            List of similar papers
        """
        query_embedding = embedding_service.generate_embedding(query_text)
        return self.search_similar_papers(query_embedding, limit, filters=filters)
    
    def get_paper_embedding(self, paper_id: str) -> Optional[np.ndarray]:
        """Retrieve embedding for a specific paper"""
        try:
            result = self.client.retrieve(
                collection_name=self.paper_collection,
                ids=[paper_id]
            )
            
            if result:
                return np.array(result[0].vector)
            return None
        except Exception as e:
            logger.error(f"Error retrieving paper embedding: {e}")
            return None
    
    def delete_paper_embedding(self, paper_id: str):
        """Delete a paper embedding"""
        try:
            self.client.delete(
                collection_name=self.paper_collection,
                points_selector=[paper_id]
            )
            logger.info(f"Deleted embedding for paper: {paper_id}")
        except Exception as e:
            logger.error(f"Error deleting paper embedding: {e}")
    
    def store_concept_embedding(
        self,
        concept_id: str,
        embedding: np.ndarray,
        metadata: Dict
    ):
        """Store a concept embedding"""
        try:
            point = PointStruct(
                id=concept_id,
                vector=embedding.tolist(),
                payload=metadata
            )
            
            self.client.upsert(
                collection_name=self.concept_collection,
                points=[point]
            )
            logger.debug(f"Stored embedding for concept: {concept_id}")
        except Exception as e:
            logger.error(f"Error storing concept embedding: {e}")
            raise
    
    def search_similar_concepts(
        self,
        query_embedding: np.ndarray,
        limit: int = 10,
        score_threshold: float = 0.8
    ) -> List[Dict]:
        """Search for similar concepts"""
        try:
            results = self.client.search(
                collection_name=self.concept_collection,
                query_vector=query_embedding.tolist(),
                limit=limit,
                score_threshold=score_threshold
            )
            
            return [
                {
                    "concept_id": result.id,
                    "score": result.score,
                    "metadata": result.payload
                }
                for result in results
            ]
        except Exception as e:
            logger.error(f"Error searching similar concepts: {e}")
            return []
    
    def get_collection_stats(self, collection_name: str) -> Dict:
        """Get statistics about a collection"""
        try:
            info = self.client.get_collection(collection_name)
            return {
                "name": collection_name,
                "vectors_count": info.vectors_count,
                "points_count": info.points_count,
                "status": info.status
            }
        except Exception as e:
            logger.error(f"Error getting collection stats: {e}")
            return {}
    
    def recommend_papers(
        self,
        positive_paper_ids: List[str],
        negative_paper_ids: Optional[List[str]] = None,
        limit: int = 10
    ) -> List[Dict]:
        """
        Recommend papers based on positive and negative examples.
        
        Args:
            positive_paper_ids: Papers the user likes
            negative_paper_ids: Papers the user dislikes
            limit: Number of recommendations
        
        Returns:
            List of recommended papers
        """
        try:
            results = self.client.recommend(
                collection_name=self.paper_collection,
                positive=positive_paper_ids,
                negative=negative_paper_ids or [],
                limit=limit
            )
            
            return [
                {
                    "paper_id": result.id,
                    "score": result.score,
                    "metadata": result.payload
                }
                for result in results
            ]
        except Exception as e:
            logger.error(f"Error getting recommendations: {e}")
            return []
    
    def find_paper_clusters(
        self,
        min_cluster_size: int = 5,
        sample_size: int = 1000
    ) -> Dict:
        """
        Find clusters of similar papers.
        
        Args:
            min_cluster_size: Minimum papers per cluster
            sample_size: Number of papers to sample for clustering
        
        Returns:
            Dictionary with cluster information
        """
        try:
            # Scroll through collection to get sample
            points = self.client.scroll(
                collection_name=self.paper_collection,
                limit=sample_size
            )[0]
            
            if len(points) < min_cluster_size:
                return {"clusters": [], "message": "Not enough papers for clustering"}
            
            # Extract embeddings
            embeddings = np.array([point.vector for point in points])
            paper_ids = [point.id for point in points]
            
            # Simple clustering using cosine similarity
            from sklearn.cluster import DBSCAN
            
            clusterer = DBSCAN(eps=0.3, min_samples=min_cluster_size, metric='cosine')
            labels = clusterer.fit_predict(embeddings)
            
            # Group papers by cluster
            clusters = {}
            for paper_id, label in zip(paper_ids, labels):
                if label == -1:  # Noise
                    continue
                if label not in clusters:
                    clusters[label] = []
                clusters[label].append(paper_id)
            
            return {
                "num_clusters": len(clusters),
                "clusters": [
                    {"cluster_id": int(cid), "paper_ids": pids, "size": len(pids)}
                    for cid, pids in clusters.items()
                ],
                "noise_points": int(np.sum(labels == -1))
            }
        except Exception as e:
            logger.error(f"Error finding clusters: {e}")
            return {"error": str(e)}
