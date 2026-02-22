from typing import List, Dict, Set, Tuple, Optional
import re
from collections import defaultdict
import logging
from difflib import SequenceMatcher
import numpy as np

logger = logging.getLogger(__name__)

class ConceptNormalizer:
    """
    Service for normalizing and clustering similar concepts.
    Handles concept deduplication, hierarchy building, and semantic grouping.
    """
    
    def __init__(self):
        self.concept_map = {}  # normalized -> canonical
        self.concept_hierarchy = {}  # parent -> children
        self.concept_synonyms = defaultdict(set)  # canonical -> synonyms
        self.concept_embeddings = {}  # concept -> embedding
        
    def normalize_concept(self, concept: str) -> str:
        """
        Normalize a concept string.
        - Lowercase
        - Remove extra whitespace
        - Remove special characters
        - Standardize abbreviations
        """
        # Lowercase
        normalized = concept.lower().strip()
        
        # Remove extra whitespace
        normalized = re.sub(r'\s+', ' ', normalized)
        
        # Remove special characters but keep hyphens and underscores
        normalized = re.sub(r'[^\w\s\-]', '', normalized)
        
        # Standardize common abbreviations
        abbreviations = {
            'ml': 'machine learning',
            'dl': 'deep learning',
            'nlp': 'natural language processing',
            'cv': 'computer vision',
            'ai': 'artificial intelligence',
            'nn': 'neural network',
            'cnn': 'convolutional neural network',
            'rnn': 'recurrent neural network',
            'lstm': 'long short-term memory',
            'gru': 'gated recurrent unit',
            'gan': 'generative adversarial network',
            'vae': 'variational autoencoder',
            'rl': 'reinforcement learning',
            'svm': 'support vector machine',
        }
        
        # Check if the entire concept is an abbreviation
        if normalized in abbreviations:
            normalized = abbreviations[normalized]
        
        return normalized
    
    def compute_string_similarity(self, str1: str, str2: str) -> float:
        """Compute similarity between two strings using SequenceMatcher"""
        return SequenceMatcher(None, str1, str2).ratio()
    
    def find_similar_concepts(
        self,
        concepts: List[str],
        similarity_threshold: float = 0.85
    ) -> Dict[str, List[str]]:
        """
        Find groups of similar concepts based on string similarity.
        
        Args:
            concepts: List of concept strings
            similarity_threshold: Minimum similarity to consider concepts similar
        
        Returns:
            Dictionary mapping canonical concept to similar variants
        """
        normalized_concepts = [self.normalize_concept(c) for c in concepts]
        
        # Build similarity groups
        groups = []
        used = set()
        
        for i, concept1 in enumerate(normalized_concepts):
            if i in used:
                continue
            
            group = [concept1]
            used.add(i)
            
            for j, concept2 in enumerate(normalized_concepts[i+1:], start=i+1):
                if j in used:
                    continue
                
                similarity = self.compute_string_similarity(concept1, concept2)
                if similarity >= similarity_threshold:
                    group.append(concept2)
                    used.add(j)
            
            if len(group) > 1:
                groups.append(group)
        
        # Create mapping with most common/shortest as canonical
        result = {}
        for group in groups:
            canonical = min(group, key=len)  # Use shortest as canonical
            result[canonical] = group
        
        return result
    
    def merge_concepts_by_embedding(
        self,
        concepts: List[str],
        embeddings: np.ndarray,
        similarity_threshold: float = 0.9
    ) -> Dict[str, List[str]]:
        """
        Merge similar concepts using embedding similarity.
        
        Args:
            concepts: List of concept strings
            embeddings: Corresponding embeddings
            similarity_threshold: Minimum cosine similarity
        
        Returns:
            Dictionary mapping canonical concept to merged concepts
        """
        if len(concepts) != len(embeddings):
            raise ValueError("Concepts and embeddings must have same length")
        
        # Normalize embeddings
        norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
        normalized_embeddings = embeddings / norms
        
        # Compute similarity matrix
        similarity_matrix = np.dot(normalized_embeddings, normalized_embeddings.T)
        
        # Find groups
        groups = []
        used = set()
        
        for i in range(len(concepts)):
            if i in used:
                continue
            
            group_indices = [i]
            used.add(i)
            
            for j in range(i+1, len(concepts)):
                if j in used:
                    continue
                
                if similarity_matrix[i, j] >= similarity_threshold:
                    group_indices.append(j)
                    used.add(j)
            
            if len(group_indices) > 1:
                groups.append([concepts[idx] for idx in group_indices])
        
        # Create mapping
        result = {}
        for group in groups:
            canonical = min(group, key=len)
            result[canonical] = group
        
        return result
    
    def build_concept_hierarchy(
        self,
        concepts: List[str],
        parent_keywords: Dict[str, List[str]] = None
    ) -> Dict[str, List[str]]:
        """
        Build a concept hierarchy based on keyword matching.
        
        Args:
            concepts: List of concepts
            parent_keywords: Dictionary of parent concept -> keywords
        
        Returns:
            Dictionary mapping parent concepts to child concepts
        """
        if parent_keywords is None:
            parent_keywords = {
                'machine learning': ['learning', 'training', 'model', 'algorithm'],
                'deep learning': ['neural', 'network', 'layer', 'deep'],
                'natural language processing': ['language', 'text', 'nlp', 'linguistic'],
                'computer vision': ['vision', 'image', 'visual', 'detection'],
                'reinforcement learning': ['reinforcement', 'agent', 'policy', 'reward'],
                'supervised learning': ['supervised', 'classification', 'regression'],
                'unsupervised learning': ['unsupervised', 'clustering', 'dimensionality'],
            }
        
        hierarchy = defaultdict(list)
        
        for concept in concepts:
            normalized = self.normalize_concept(concept)
            
            for parent, keywords in parent_keywords.items():
                if any(keyword in normalized for keyword in keywords):
                    hierarchy[parent].append(concept)
        
        return dict(hierarchy)
    
    def extract_concept_relationships(
        self,
        concepts: List[str],
        co_occurrence_matrix: np.ndarray,
        threshold: int = 5
    ) -> List[Tuple[str, str, int]]:
        """
        Extract relationships between concepts based on co-occurrence.
        
        Args:
            concepts: List of concepts
            co_occurrence_matrix: Matrix of co-occurrence counts
            threshold: Minimum co-occurrence count
        
        Returns:
            List of (concept1, concept2, count) tuples
        """
        relationships = []
        
        for i in range(len(concepts)):
            for j in range(i+1, len(concepts)):
                count = co_occurrence_matrix[i, j]
                if count >= threshold:
                    relationships.append((concepts[i], concepts[j], int(count)))
        
        # Sort by count descending
        relationships.sort(key=lambda x: x[2], reverse=True)
        
        return relationships
    
    def identify_trending_concepts(
        self,
        concept_counts: Dict[str, List[Tuple[str, int]]],
        window_size: int = 3
    ) -> List[Dict]:
        """
        Identify trending concepts based on temporal frequency.
        
        Args:
            concept_counts: Dict mapping time period -> [(concept, count)]
            window_size: Number of periods to consider for trend
        
        Returns:
            List of trending concepts with growth metrics
        """
        trending = []
        
        periods = sorted(concept_counts.keys())
        if len(periods) < window_size:
            return trending
        
        # Get concepts from recent periods
        recent_periods = periods[-window_size:]
        older_periods = periods[-2*window_size:-window_size] if len(periods) >= 2*window_size else []
        
        # Count occurrences in recent vs older periods
        recent_counts = defaultdict(int)
        older_counts = defaultdict(int)
        
        for period in recent_periods:
            for concept, count in concept_counts[period]:
                recent_counts[concept] += count
        
        for period in older_periods:
            for concept, count in concept_counts[period]:
                older_counts[concept] += count
        
        # Calculate growth
        for concept, recent_count in recent_counts.items():
            older_count = older_counts.get(concept, 0)
            
            if older_count == 0:
                growth_rate = float('inf') if recent_count > 0 else 0
            else:
                growth_rate = (recent_count - older_count) / older_count
            
            if growth_rate > 0.5:  # 50% growth threshold
                trending.append({
                    'concept': concept,
                    'recent_count': recent_count,
                    'older_count': older_count,
                    'growth_rate': growth_rate if growth_rate != float('inf') else 999.0
                })
        
        # Sort by growth rate
        trending.sort(key=lambda x: x['growth_rate'], reverse=True)
        
        return trending
    
    def create_concept_graph(
        self,
        concepts: List[str],
        relationships: List[Tuple[str, str, int]]
    ) -> Dict:
        """
        Create a graph representation of concepts and their relationships.
        
        Args:
            concepts: List of concepts
            relationships: List of (concept1, concept2, weight) tuples
        
        Returns:
            Dictionary with nodes and edges
        """
        nodes = [
            {"id": i, "label": concept, "normalized": self.normalize_concept(concept)}
            for i, concept in enumerate(concepts)
        ]
        
        # Create concept to index mapping
        concept_to_idx = {concept: i for i, concept in enumerate(concepts)}
        
        edges = []
        for concept1, concept2, weight in relationships:
            if concept1 in concept_to_idx and concept2 in concept_to_idx:
                edges.append({
                    "source": concept_to_idx[concept1],
                    "target": concept_to_idx[concept2],
                    "weight": weight
                })
        
        return {
            "nodes": nodes,
            "edges": edges,
            "num_nodes": len(nodes),
            "num_edges": len(edges)
        }
    
    def get_concept_statistics(
        self,
        concepts: List[str],
        concept_counts: Dict[str, int]
    ) -> Dict:
        """Get statistics about concepts"""
        total_concepts = len(concepts)
        unique_normalized = len(set(self.normalize_concept(c) for c in concepts))
        
        # Get top concepts
        sorted_concepts = sorted(
            concept_counts.items(),
            key=lambda x: x[1],
            reverse=True
        )
        
        return {
            "total_concepts": total_concepts,
            "unique_concepts": unique_normalized,
            "deduplication_rate": 1 - (unique_normalized / total_concepts) if total_concepts > 0 else 0,
            "top_concepts": sorted_concepts[:20],
            "average_count": sum(concept_counts.values()) / len(concept_counts) if concept_counts else 0
        }
