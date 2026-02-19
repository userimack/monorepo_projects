from typing import List, Dict, Optional, Tuple
import numpy as np
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
import logging
import json

logger = logging.getLogger(__name__)

class HypothesisGenerator:
    """
    Service for generating research hypotheses based on detected gaps.
    Creates testable hypotheses from knowledge graph patterns and trends.
    """
    
    def __init__(
        self,
        db: AsyncSession,
        gap_detector=None,
        embedding_service=None,
        vector_store=None
    ):
        self.db = db
        self.gap_detector = gap_detector
        self.embedding_service = embedding_service
        self.vector_store = vector_store
    
    async def generate_from_concept_gap(
        self,
        concept1: str,
        concept2: str,
        gap_metrics: Dict
    ) -> Dict:
        """
        Generate hypothesis from a concept gap.
        
        Args:
            concept1: First concept
            concept2: Second concept
            gap_metrics: Metrics about the gap
        
        Returns:
            Hypothesis dictionary
        """
        # Get context about each concept
        context1 = await self._get_concept_context(concept1)
        context2 = await self._get_concept_context(concept2)
        
        # Generate hypothesis text
        hypothesis_text = self._generate_concept_hypothesis_text(
            concept1, concept2, context1, context2
        )
        
        # Calculate novelty and feasibility
        novelty_score = self._calculate_novelty_score(gap_metrics)
        feasibility_score = await self._calculate_feasibility_score(
            concept1, concept2, gap_metrics
        )
        
        hypothesis = {
            'type': 'concept_combination',
            'hypothesis': hypothesis_text,
            'concepts': [concept1, concept2],
            'novelty_score': novelty_score,
            'feasibility_score': feasibility_score,
            'confidence_score': (novelty_score + feasibility_score) / 2,
            'gap_metrics': gap_metrics,
            'supporting_evidence': {
                'concept1_papers': context1.get('paper_count', 0),
                'concept2_papers': context2.get('paper_count', 0),
                'co_occurrences': gap_metrics.get('co_occurrence_count', 0)
            },
            'generated_at': datetime.now().isoformat()
        }
        
        return hypothesis
    
    async def generate_from_methodological_gap(
        self,
        concept: str,
        method: str,
        gap_metrics: Dict
    ) -> Dict:
        """
        Generate hypothesis from a methodological gap.
        
        Args:
            concept: Target concept
            method: Method to apply
            gap_metrics: Gap metrics
        
        Returns:
            Hypothesis dictionary
        """
        # Get context
        concept_context = await self._get_concept_context(concept)
        method_context = await self._get_method_context(method)
        
        # Generate hypothesis
        hypothesis_text = self._generate_method_hypothesis_text(
            concept, method, concept_context, method_context
        )
        
        novelty_score = 8.0  # High novelty for unexplored combinations
        feasibility_score = min(
            method_context.get('paper_count', 0) / 10.0,
            10.0
        )
        
        hypothesis = {
            'type': 'methodological_application',
            'hypothesis': hypothesis_text,
            'concept': concept,
            'method': method,
            'novelty_score': novelty_score,
            'feasibility_score': feasibility_score,
            'confidence_score': (novelty_score + feasibility_score) / 2,
            'gap_metrics': gap_metrics,
            'supporting_evidence': {
                'concept_papers': concept_context.get('paper_count', 0),
                'method_papers': method_context.get('paper_count', 0),
                'method_success_rate': method_context.get('success_indicators', 0)
            },
            'generated_at': datetime.now().isoformat()
        }
        
        return hypothesis
    
    async def generate_from_temporal_gap(
        self,
        concept: str,
        gap_metrics: Dict
    ) -> Dict:
        """
        Generate hypothesis from a temporal gap (declining concept).
        
        Args:
            concept: Declining concept
            gap_metrics: Temporal metrics
        
        Returns:
            Hypothesis dictionary
        """
        context = await self._get_concept_context(concept)
        recent_trends = await self._get_recent_trends()
        
        hypothesis_text = self._generate_revival_hypothesis_text(
            concept, gap_metrics, recent_trends
        )
        
        novelty_score = 7.0  # Moderate novelty for revivals
        feasibility_score = min(
            gap_metrics.get('early_papers', 0) / 10.0,
            10.0
        )
        
        hypothesis = {
            'type': 'concept_revival',
            'hypothesis': hypothesis_text,
            'concept': concept,
            'novelty_score': novelty_score,
            'feasibility_score': feasibility_score,
            'confidence_score': (novelty_score + feasibility_score) / 2,
            'gap_metrics': gap_metrics,
            'supporting_evidence': {
                'historical_papers': gap_metrics.get('early_papers', 0),
                'recent_papers': gap_metrics.get('recent_papers', 0),
                'decline_rate': gap_metrics.get('decline_rate', 0)
            },
            'generated_at': datetime.now().isoformat()
        }
        
        return hypothesis
    
    async def generate_from_cross_domain_gap(
        self,
        concept: str,
        source_domain: str,
        target_domain: str,
        gap_metrics: Dict
    ) -> Dict:
        """
        Generate hypothesis from cross-domain transfer opportunity.
        
        Args:
            concept: Concept to transfer
            source_domain: Source domain
            target_domain: Target domain
            gap_metrics: Gap metrics
        
        Returns:
            Hypothesis dictionary
        """
        hypothesis_text = self._generate_transfer_hypothesis_text(
            concept, source_domain, target_domain
        )
        
        novelty_score = 8.5  # High novelty for cross-domain transfers
        feasibility_score = min(
            gap_metrics.get('source_papers', 0) / 5.0,
            10.0
        )
        
        hypothesis = {
            'type': 'cross_domain_transfer',
            'hypothesis': hypothesis_text,
            'concept': concept,
            'source_domain': source_domain,
            'target_domain': target_domain,
            'novelty_score': novelty_score,
            'feasibility_score': feasibility_score,
            'confidence_score': (novelty_score + feasibility_score) / 2,
            'gap_metrics': gap_metrics,
            'supporting_evidence': {
                'source_papers': gap_metrics.get('source_papers', 0),
                'transfer_potential': 'high'
            },
            'generated_at': datetime.now().isoformat()
        }
        
        return hypothesis
    
    async def generate_from_citation_gap(
        self,
        paper1: Dict,
        paper2: Dict,
        gap_metrics: Dict
    ) -> Dict:
        """
        Generate hypothesis from citation bridge opportunity.
        
        Args:
            paper1: First paper info
            paper2: Second paper info
            gap_metrics: Citation metrics
        
        Returns:
            Hypothesis dictionary
        """
        hypothesis_text = self._generate_bridge_hypothesis_text(
            paper1, paper2, gap_metrics
        )
        
        novelty_score = 7.5
        feasibility_score = min(
            gap_metrics.get('common_citers', 0) / 3.0,
            10.0
        )
        
        hypothesis = {
            'type': 'citation_bridge',
            'hypothesis': hypothesis_text,
            'paper1': paper1,
            'paper2': paper2,
            'novelty_score': novelty_score,
            'feasibility_score': feasibility_score,
            'confidence_score': (novelty_score + feasibility_score) / 2,
            'gap_metrics': gap_metrics,
            'supporting_evidence': {
                'common_citers': gap_metrics.get('common_citers', 0),
                'paper1_citations': paper1.get('citations', 0),
                'paper2_citations': paper2.get('citations', 0)
            },
            'generated_at': datetime.now().isoformat()
        }
        
        return hypothesis
    
    async def generate_hypotheses_from_gaps(
        self,
        gaps: Dict[str, List[Dict]],
        max_per_type: int = 10
    ) -> List[Dict]:
        """
        Generate hypotheses from all detected gaps.
        
        Args:
            gaps: Dictionary of gap types and their instances
            max_per_type: Maximum hypotheses per gap type
        
        Returns:
            List of generated hypotheses
        """
        hypotheses = []
        
        # Process concept gaps
        for gap in gaps.get('concept_gaps', [])[:max_per_type]:
            try:
                hypothesis = await self.generate_from_concept_gap(
                    gap['concept1'],
                    gap['concept2'],
                    gap
                )
                hypotheses.append(hypothesis)
            except Exception as e:
                logger.error(f"Error generating concept hypothesis: {e}")
        
        # Process methodological gaps
        for gap in gaps.get('methodological_gaps', [])[:max_per_type]:
            try:
                hypothesis = await self.generate_from_methodological_gap(
                    gap['concept'],
                    gap['method'],
                    gap
                )
                hypotheses.append(hypothesis)
            except Exception as e:
                logger.error(f"Error generating methodological hypothesis: {e}")
        
        # Process temporal gaps
        for gap in gaps.get('temporal_gaps', [])[:max_per_type]:
            try:
                hypothesis = await self.generate_from_temporal_gap(
                    gap['concept'],
                    gap
                )
                hypotheses.append(hypothesis)
            except Exception as e:
                logger.error(f"Error generating temporal hypothesis: {e}")
        
        # Process cross-domain gaps
        for gap in gaps.get('cross_domain_gaps', [])[:max_per_type]:
            try:
                hypothesis = await self.generate_from_cross_domain_gap(
                    gap['concept'],
                    gap['source_domain'],
                    gap['target_domain'],
                    gap
                )
                hypotheses.append(hypothesis)
            except Exception as e:
                logger.error(f"Error generating cross-domain hypothesis: {e}")
        
        # Process citation gaps
        for gap in gaps.get('citation_gaps', [])[:max_per_type]:
            try:
                hypothesis = await self.generate_from_citation_gap(
                    gap['paper1'],
                    gap['paper2'],
                    gap
                )
                hypotheses.append(hypothesis)
            except Exception as e:
                logger.error(f"Error generating citation hypothesis: {e}")
        
        # Sort by confidence score
        hypotheses.sort(key=lambda x: x['confidence_score'], reverse=True)
        
        return hypotheses
    
    async def store_hypothesis(self, hypothesis: Dict) -> str:
        """
        Store hypothesis in database.
        
        Args:
            hypothesis: Hypothesis dictionary
        
        Returns:
            Hypothesis ID
        """
        query = """
            INSERT INTO hypotheses (
                hypothesis_text, hypothesis_type, concepts_involved,
                novelty_score, feasibility_score, confidence_score,
                supporting_evidence, status
            ) VALUES (
                :hypothesis_text, :hypothesis_type, :concepts_involved,
                :novelty_score, :feasibility_score, :confidence_score,
                :supporting_evidence, 'generated'
            ) RETURNING id
        """
        
        concepts = []
        if 'concepts' in hypothesis:
            concepts = hypothesis['concepts']
        elif 'concept' in hypothesis:
            concepts = [hypothesis['concept']]
        
        result = await self.db.execute(
            text(query),
            {
                'hypothesis_text': hypothesis['hypothesis'],
                'hypothesis_type': hypothesis['type'],
                'concepts_involved': concepts,
                'novelty_score': hypothesis['novelty_score'],
                'feasibility_score': hypothesis['feasibility_score'],
                'confidence_score': hypothesis['confidence_score'],
                'supporting_evidence': json.dumps(hypothesis.get('supporting_evidence', {}))
            }
        )
        
        hypothesis_id = result.fetchone()[0]
        await self.db.commit()
        
        return str(hypothesis_id)
    
    # Helper methods for generating hypothesis text
    
    def _generate_concept_hypothesis_text(
        self,
        concept1: str,
        concept2: str,
        context1: Dict,
        context2: Dict
    ) -> str:
        """Generate natural language hypothesis for concept combination"""
        return (
            f"Applying {concept1} techniques to {concept2} problems could yield "
            f"novel insights. While both concepts are well-established independently "
            f"({context1.get('paper_count', 0)} and {context2.get('paper_count', 0)} papers respectively), "
            f"their combination remains underexplored, presenting an opportunity for "
            f"innovative research."
        )
    
    def _generate_method_hypothesis_text(
        self,
        concept: str,
        method: str,
        concept_context: Dict,
        method_context: Dict
    ) -> str:
        """Generate hypothesis for methodological application"""
        return (
            f"The {method} method, which has been successfully applied in "
            f"{method_context.get('paper_count', 0)} studies, has not yet been "
            f"systematically applied to {concept}. Given the method's proven effectiveness "
            f"and the active research in {concept} ({concept_context.get('paper_count', 0)} papers), "
            f"this application could address current limitations and open new research directions."
        )
    
    def _generate_revival_hypothesis_text(
        self,
        concept: str,
        gap_metrics: Dict,
        recent_trends: List[str]
    ) -> str:
        """Generate hypothesis for concept revival"""
        return (
            f"The concept of {concept}, which saw significant research activity "
            f"({gap_metrics.get('early_papers', 0)} papers) but has since declined "
            f"({gap_metrics.get('recent_papers', 0)} recent papers), may be ripe for "
            f"revival in light of recent advances in {', '.join(recent_trends[:3])}. "
            f"Modern techniques could address previous limitations and unlock new potential."
        )
    
    def _generate_transfer_hypothesis_text(
        self,
        concept: str,
        source_domain: str,
        target_domain: str
    ) -> str:
        """Generate hypothesis for cross-domain transfer"""
        return (
            f"The {concept} approach, well-established in {source_domain}, "
            f"could be effectively transferred to {target_domain}. The fundamental "
            f"principles underlying {concept} may address key challenges in {target_domain}, "
            f"offering a fresh perspective and potentially breakthrough results."
        )
    
    def _generate_bridge_hypothesis_text(
        self,
        paper1: Dict,
        paper2: Dict,
        gap_metrics: Dict
    ) -> str:
        """Generate hypothesis for citation bridge"""
        return (
            f"Research bridging '{paper1.get('title', 'Paper 1')}' and "
            f"'{paper2.get('title', 'Paper 2')}' could synthesize their complementary "
            f"insights. With {gap_metrics.get('common_citers', 0)} papers citing both, "
            f"there is clear community interest, yet no direct integration exists. "
            f"A unified framework could advance both research directions."
        )
    
    # Helper methods for context and scoring
    
    async def _get_concept_context(self, concept: str) -> Dict:
        """Get context about a concept"""
        query = """
            SELECT 
                COUNT(DISTINCT paper_id) as paper_count,
                COUNT(*) as mention_count
            FROM extracted_entities
            WHERE normalized_form ILIKE :concept
        """
        
        result = await self.db.execute(
            text(query),
            {'concept': f'%{concept}%'}
        )
        row = result.fetchone()
        
        return {
            'paper_count': row.paper_count if row else 0,
            'mention_count': row.mention_count if row else 0
        }
    
    async def _get_method_context(self, method: str) -> Dict:
        """Get context about a method"""
        return await self._get_concept_context(method)
    
    async def _get_recent_trends(self) -> List[str]:
        """Get recent trending concepts"""
        query = """
            SELECT normalized_form, COUNT(*) as count
            FROM extracted_entities
            WHERE created_at >= NOW() - INTERVAL '6 months'
                AND entity_type IN ('concepts', 'methods')
            GROUP BY normalized_form
            ORDER BY count DESC
            LIMIT 10
        """
        
        result = await self.db.execute(text(query))
        return [row.normalized_form for row in result.fetchall()]
    
    def _calculate_novelty_score(self, gap_metrics: Dict) -> float:
        """Calculate novelty score from gap metrics"""
        opportunity_score = gap_metrics.get('opportunity_score', 5.0)
        return min(opportunity_score, 10.0)
    
    async def _calculate_feasibility_score(
        self,
        concept1: str,
        concept2: str,
        gap_metrics: Dict
    ) -> float:
        """Calculate feasibility score"""
        # Base on existing research volume
        c1_papers = gap_metrics.get('concept1_papers', 0)
        c2_papers = gap_metrics.get('concept2_papers', 0)
        
        # More existing research = higher feasibility
        total_papers = c1_papers + c2_papers
        feasibility = min(total_papers / 20.0, 10.0)
        
        return feasibility
