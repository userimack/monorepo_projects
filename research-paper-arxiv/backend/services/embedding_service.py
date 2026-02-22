from transformers import AutoTokenizer, AutoModel
import torch
import numpy as np
from typing import List, Dict, Optional
import logging
from functools import lru_cache

logger = logging.getLogger(__name__)

class EmbeddingService:
    """
    Service for generating embeddings using SPECTER2 model for scientific papers.
    SPECTER2 is specifically trained on scientific literature for better semantic understanding.
    """
    
    def __init__(self, model_name: str = "allenai/specter2_base"):
        self.model_name = model_name
        self.tokenizer = None
        self.model = None
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.max_length = 512
        self.embedding_dim = 768
        
    async def initialize(self):
        """Initialize the SPECTER2 model and tokenizer"""
        try:
            logger.info(f"Loading SPECTER2 model: {self.model_name}")
            self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
            self.model = AutoModel.from_pretrained(self.model_name)
            self.model.to(self.device)
            self.model.eval()
            logger.info(f"SPECTER2 model loaded successfully on {self.device}")
        except Exception as e:
            logger.error(f"Error loading SPECTER2 model: {e}")
            logger.warning("Falling back to sentence-transformers/allenai-specter")
            try:
                self.model_name = "sentence-transformers/allenai-specter"
                self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
                self.model = AutoModel.from_pretrained(self.model_name)
                self.model.to(self.device)
                self.model.eval()
                logger.info("Fallback model loaded successfully")
            except Exception as e2:
                logger.error(f"Failed to load fallback model: {e2}")
                raise
    
    def _prepare_text(self, title: str, abstract: str) -> str:
        """
        Prepare paper text for embedding generation.
        SPECTER2 works best with title + abstract.
        """
        text = f"{title} [SEP] {abstract}" if abstract else title
        return text.strip()
    
    def generate_embedding(self, text: str) -> np.ndarray:
        """Generate embedding for a single text"""
        if not self.model or not self.tokenizer:
            raise RuntimeError("Model not initialized. Call initialize() first.")
        
        inputs = self.tokenizer(
            text,
            padding=True,
            truncation=True,
            max_length=self.max_length,
            return_tensors="pt"
        )
        
        inputs = {k: v.to(self.device) for k, v in inputs.items()}
        
        with torch.no_grad():
            outputs = self.model(**inputs)
            # Use CLS token embedding
            embedding = outputs.last_hidden_state[:, 0, :].cpu().numpy()
        
        return embedding[0]
    
    def generate_paper_embedding(self, title: str, abstract: str = "") -> np.ndarray:
        """Generate embedding for a paper given title and abstract"""
        text = self._prepare_text(title, abstract)
        return self.generate_embedding(text)
    
    def generate_batch_embeddings(self, texts: List[str], batch_size: int = 8) -> np.ndarray:
        """Generate embeddings for multiple texts in batches"""
        if not self.model or not self.tokenizer:
            raise RuntimeError("Model not initialized. Call initialize() first.")
        
        all_embeddings = []
        
        for i in range(0, len(texts), batch_size):
            batch_texts = texts[i:i + batch_size]
            
            inputs = self.tokenizer(
                batch_texts,
                padding=True,
                truncation=True,
                max_length=self.max_length,
                return_tensors="pt"
            )
            
            inputs = {k: v.to(self.device) for k, v in inputs.items()}
            
            with torch.no_grad():
                outputs = self.model(**inputs)
                embeddings = outputs.last_hidden_state[:, 0, :].cpu().numpy()
            
            all_embeddings.append(embeddings)
        
        return np.vstack(all_embeddings)
    
    def generate_paper_batch_embeddings(
        self, 
        papers: List[Dict[str, str]], 
        batch_size: int = 8
    ) -> np.ndarray:
        """
        Generate embeddings for multiple papers.
        
        Args:
            papers: List of dicts with 'title' and 'abstract' keys
            batch_size: Number of papers to process at once
        
        Returns:
            numpy array of shape (num_papers, embedding_dim)
        """
        texts = [
            self._prepare_text(paper.get('title', ''), paper.get('abstract', ''))
            for paper in papers
        ]
        return self.generate_batch_embeddings(texts, batch_size)
    
    def compute_similarity(self, embedding1: np.ndarray, embedding2: np.ndarray) -> float:
        """Compute cosine similarity between two embeddings"""
        dot_product = np.dot(embedding1, embedding2)
        norm1 = np.linalg.norm(embedding1)
        norm2 = np.linalg.norm(embedding2)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return float(dot_product / (norm1 * norm2))
    
    def find_similar_papers(
        self, 
        query_embedding: np.ndarray, 
        paper_embeddings: np.ndarray,
        top_k: int = 10
    ) -> List[tuple]:
        """
        Find most similar papers to a query embedding.
        
        Args:
            query_embedding: Query paper embedding
            paper_embeddings: Array of paper embeddings (num_papers, embedding_dim)
            top_k: Number of similar papers to return
        
        Returns:
            List of (index, similarity_score) tuples
        """
        # Normalize embeddings
        query_norm = query_embedding / np.linalg.norm(query_embedding)
        paper_norms = paper_embeddings / np.linalg.norm(paper_embeddings, axis=1, keepdims=True)
        
        # Compute cosine similarities
        similarities = np.dot(paper_norms, query_norm)
        
        # Get top-k indices
        top_indices = np.argsort(similarities)[::-1][:top_k]
        
        results = [(int(idx), float(similarities[idx])) for idx in top_indices]
        return results
    
    def cluster_embeddings(
        self, 
        embeddings: np.ndarray, 
        n_clusters: int = 10,
        method: str = "kmeans"
    ) -> np.ndarray:
        """
        Cluster embeddings using specified method.
        
        Args:
            embeddings: Array of embeddings (num_items, embedding_dim)
            n_clusters: Number of clusters
            method: Clustering method ('kmeans' or 'hierarchical')
        
        Returns:
            Array of cluster labels
        """
        from sklearn.cluster import KMeans, AgglomerativeClustering
        
        if method == "kmeans":
            clusterer = KMeans(n_clusters=n_clusters, random_state=42)
        elif method == "hierarchical":
            clusterer = AgglomerativeClustering(n_clusters=n_clusters)
        else:
            raise ValueError(f"Unknown clustering method: {method}")
        
        labels = clusterer.fit_predict(embeddings)
        return labels
    
    def reduce_dimensions(
        self, 
        embeddings: np.ndarray, 
        n_components: int = 2,
        method: str = "umap"
    ) -> np.ndarray:
        """
        Reduce embedding dimensions for visualization.
        
        Args:
            embeddings: Array of embeddings (num_items, embedding_dim)
            n_components: Target dimensionality (2 or 3 for visualization)
            method: Reduction method ('umap', 'tsne', or 'pca')
        
        Returns:
            Reduced embeddings
        """
        if method == "umap":
            try:
                from umap import UMAP
                reducer = UMAP(n_components=n_components, random_state=42)
                return reducer.fit_transform(embeddings)
            except ImportError:
                logger.warning("UMAP not available, falling back to PCA")
                method = "pca"
        
        if method == "tsne":
            from sklearn.manifold import TSNE
            reducer = TSNE(n_components=n_components, random_state=42)
            return reducer.fit_transform(embeddings)
        
        elif method == "pca":
            from sklearn.decomposition import PCA
            reducer = PCA(n_components=n_components, random_state=42)
            return reducer.fit_transform(embeddings)
        
        else:
            raise ValueError(f"Unknown reduction method: {method}")
    
    def get_embedding_stats(self, embeddings: np.ndarray) -> Dict:
        """Get statistics about embeddings"""
        return {
            "count": len(embeddings),
            "dimension": embeddings.shape[1] if len(embeddings) > 0 else 0,
            "mean_norm": float(np.mean(np.linalg.norm(embeddings, axis=1))),
            "std_norm": float(np.std(np.linalg.norm(embeddings, axis=1))),
            "min_value": float(np.min(embeddings)),
            "max_value": float(np.max(embeddings)),
            "mean_value": float(np.mean(embeddings)),
        }
