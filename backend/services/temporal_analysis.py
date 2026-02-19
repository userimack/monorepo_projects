from typing import List, Dict, Optional, Tuple
from datetime import datetime, timedelta
from collections import defaultdict
import numpy as np
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
import logging

logger = logging.getLogger(__name__)

class TemporalAnalysisService:
    """
    Service for analyzing temporal patterns in research.
    Tracks concept evolution, citation trends, and emerging topics.
    """
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def get_concept_evolution(
        self,
        concept: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        interval: str = "month"
    ) -> Dict:
        """
        Track how a concept evolves over time.
        
        Args:
            concept: Concept to track
            start_date: Start date for analysis
            end_date: End date for analysis
            interval: Time interval ('day', 'week', 'month', 'year')
        
        Returns:
            Time series data for concept frequency
        """
        if not start_date:
            start_date = datetime.now() - timedelta(days=365)
        if not end_date:
            end_date = datetime.now()
        
        # Map interval to PostgreSQL date_trunc format
        interval_map = {
            'day': 'day',
            'week': 'week',
            'month': 'month',
            'year': 'year'
        }
        
        trunc_interval = interval_map.get(interval, 'month')
        
        query = """
            SELECT 
                date_trunc(:interval, p.published_date) as period,
                COUNT(DISTINCT p.id) as paper_count,
                COUNT(e.id) as mention_count
            FROM papers p
            LEFT JOIN extracted_entities e ON p.id = e.paper_id
            WHERE e.normalized_form ILIKE :concept
                AND p.published_date >= :start_date
                AND p.published_date <= :end_date
            GROUP BY period
            ORDER BY period
        """
        
        result = await self.db.execute(
            text(query),
            {
                "interval": trunc_interval,
                "concept": f"%{concept}%",
                "start_date": start_date,
                "end_date": end_date
            }
        )
        
        data = [dict(row._mapping) for row in result.fetchall()]
        
        return {
            "concept": concept,
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "interval": interval,
            "data": data,
            "total_papers": sum(d['paper_count'] for d in data),
            "total_mentions": sum(d['mention_count'] for d in data)
        }
    
    async def identify_emerging_topics(
        self,
        lookback_months: int = 6,
        comparison_months: int = 12,
        min_papers: int = 5,
        growth_threshold: float = 2.0
    ) -> List[Dict]:
        """
        Identify emerging research topics based on growth rate.
        
        Args:
            lookback_months: Recent period to analyze
            comparison_months: Historical period for comparison
            min_papers: Minimum papers to consider
            growth_threshold: Minimum growth rate (e.g., 2.0 = 100% growth)
        
        Returns:
            List of emerging topics with growth metrics
        """
        recent_start = datetime.now() - timedelta(days=lookback_months * 30)
        historical_start = datetime.now() - timedelta(days=comparison_months * 30)
        historical_end = recent_start
        
        query = """
            WITH recent_concepts AS (
                SELECT 
                    e.normalized_form as concept,
                    COUNT(DISTINCT p.id) as paper_count
                FROM extracted_entities e
                JOIN papers p ON e.paper_id = p.id
                WHERE p.published_date >= :recent_start
                    AND e.entity_type IN ('concepts', 'methods')
                GROUP BY e.normalized_form
                HAVING COUNT(DISTINCT p.id) >= :min_papers
            ),
            historical_concepts AS (
                SELECT 
                    e.normalized_form as concept,
                    COUNT(DISTINCT p.id) as paper_count
                FROM extracted_entities e
                JOIN papers p ON e.paper_id = p.id
                WHERE p.published_date >= :historical_start
                    AND p.published_date < :historical_end
                    AND e.entity_type IN ('concepts', 'methods')
                GROUP BY e.normalized_form
            )
            SELECT 
                r.concept,
                r.paper_count as recent_count,
                COALESCE(h.paper_count, 0) as historical_count,
                CASE 
                    WHEN COALESCE(h.paper_count, 0) = 0 THEN 999.0
                    ELSE (r.paper_count::float - h.paper_count) / h.paper_count
                END as growth_rate
            FROM recent_concepts r
            LEFT JOIN historical_concepts h ON r.concept = h.concept
            WHERE CASE 
                    WHEN COALESCE(h.paper_count, 0) = 0 THEN r.paper_count >= :min_papers
                    ELSE (r.paper_count::float - h.paper_count) / h.paper_count >= :growth_threshold
                END
            ORDER BY growth_rate DESC
            LIMIT 50
        """
        
        result = await self.db.execute(
            text(query),
            {
                "recent_start": recent_start,
                "historical_start": historical_start,
                "historical_end": historical_end,
                "min_papers": min_papers,
                "growth_threshold": growth_threshold - 1.0  # Convert to percentage
            }
        )
        
        emerging = [dict(row._mapping) for row in result.fetchall()]
        
        return emerging
    
    async def analyze_citation_trends(
        self,
        paper_id: str,
        months: int = 12
    ) -> Dict:
        """
        Analyze citation trends for a paper over time.
        
        Args:
            paper_id: Paper to analyze
            months: Number of months to analyze
        
        Returns:
            Citation trend data
        """
        start_date = datetime.now() - timedelta(days=months * 30)
        
        query = """
            SELECT 
                date_trunc('month', citing.published_date) as period,
                COUNT(*) as citation_count
            FROM citations c
            JOIN papers citing ON c.citing_paper_id = citing.id
            WHERE c.cited_paper_id = :paper_id
                AND citing.published_date >= :start_date
            GROUP BY period
            ORDER BY period
        """
        
        result = await self.db.execute(
            text(query),
            {"paper_id": paper_id, "start_date": start_date}
        )
        
        data = [dict(row._mapping) for row in result.fetchall()]
        
        return {
            "paper_id": paper_id,
            "months_analyzed": months,
            "data": data,
            "total_citations": sum(d['citation_count'] for d in data)
        }
    
    async def get_research_velocity(
        self,
        category: Optional[str] = None,
        months: int = 24
    ) -> Dict:
        """
        Measure research velocity (publication rate) over time.
        
        Args:
            category: Optional category filter
            months: Number of months to analyze
        
        Returns:
            Publication velocity metrics
        """
        start_date = datetime.now() - timedelta(days=months * 30)
        
        query = """
            SELECT 
                date_trunc('month', published_date) as period,
                COUNT(*) as paper_count,
                COUNT(DISTINCT primary_category) as category_count
            FROM papers
            WHERE published_date >= :start_date
        """
        
        params = {"start_date": start_date}
        
        if category:
            query += " AND :category = ANY(categories)"
            params["category"] = category
        
        query += " GROUP BY period ORDER BY period"
        
        result = await self.db.execute(text(query), params)
        data = [dict(row._mapping) for row in result.fetchall()]
        
        # Calculate velocity metrics
        if len(data) >= 2:
            recent_avg = np.mean([d['paper_count'] for d in data[-3:]])
            older_avg = np.mean([d['paper_count'] for d in data[:3]])
            acceleration = (recent_avg - older_avg) / older_avg if older_avg > 0 else 0
        else:
            acceleration = 0
        
        return {
            "category": category or "all",
            "months_analyzed": months,
            "data": data,
            "total_papers": sum(d['paper_count'] for d in data),
            "average_monthly": np.mean([d['paper_count'] for d in data]) if data else 0,
            "acceleration": acceleration
        }
    
    async def find_concept_co_evolution(
        self,
        concept1: str,
        concept2: str,
        months: int = 24
    ) -> Dict:
        """
        Analyze how two concepts co-evolve over time.
        
        Args:
            concept1: First concept
            concept2: Second concept
            months: Number of months to analyze
        
        Returns:
            Co-evolution metrics
        """
        start_date = datetime.now() - timedelta(days=months * 30)
        
        query = """
            SELECT 
                date_trunc('month', p.published_date) as period,
                COUNT(DISTINCT CASE WHEN e.normalized_form ILIKE :concept1 THEN p.id END) as concept1_count,
                COUNT(DISTINCT CASE WHEN e.normalized_form ILIKE :concept2 THEN p.id END) as concept2_count,
                COUNT(DISTINCT CASE 
                    WHEN e.normalized_form ILIKE :concept1 
                    AND EXISTS (
                        SELECT 1 FROM extracted_entities e2 
                        WHERE e2.paper_id = p.id 
                        AND e2.normalized_form ILIKE :concept2
                    )
                    THEN p.id 
                END) as co_occurrence_count
            FROM papers p
            JOIN extracted_entities e ON p.id = e.paper_id
            WHERE p.published_date >= :start_date
            GROUP BY period
            ORDER BY period
        """
        
        result = await self.db.execute(
            text(query),
            {
                "concept1": f"%{concept1}%",
                "concept2": f"%{concept2}%",
                "start_date": start_date
            }
        )
        
        data = [dict(row._mapping) for row in result.fetchall()]
        
        # Calculate correlation
        if len(data) >= 3:
            c1_counts = [d['concept1_count'] for d in data]
            c2_counts = [d['concept2_count'] for d in data]
            correlation = np.corrcoef(c1_counts, c2_counts)[0, 1] if len(c1_counts) > 1 else 0
        else:
            correlation = 0
        
        return {
            "concept1": concept1,
            "concept2": concept2,
            "months_analyzed": months,
            "data": data,
            "correlation": float(correlation),
            "total_co_occurrences": sum(d['co_occurrence_count'] for d in data)
        }
    
    async def predict_future_trends(
        self,
        concept: str,
        historical_months: int = 12,
        forecast_months: int = 6
    ) -> Dict:
        """
        Predict future trends for a concept using simple linear regression.
        
        Args:
            concept: Concept to predict
            historical_months: Historical data to use
            forecast_months: Months to forecast
        
        Returns:
            Prediction data
        """
        # Get historical data
        evolution = await self.get_concept_evolution(
            concept=concept,
            start_date=datetime.now() - timedelta(days=historical_months * 30),
            interval="month"
        )
        
        data = evolution['data']
        
        if len(data) < 3:
            return {
                "concept": concept,
                "error": "Insufficient historical data for prediction"
            }
        
        # Prepare data for regression
        X = np.arange(len(data)).reshape(-1, 1)
        y = np.array([d['paper_count'] for d in data])
        
        # Simple linear regression
        from sklearn.linear_model import LinearRegression
        model = LinearRegression()
        model.fit(X, y)
        
        # Forecast
        future_X = np.arange(len(data), len(data) + forecast_months).reshape(-1, 1)
        predictions = model.predict(future_X)
        
        # Calculate confidence (R² score)
        confidence = model.score(X, y)
        
        return {
            "concept": concept,
            "historical_months": historical_months,
            "forecast_months": forecast_months,
            "historical_data": data,
            "predictions": [
                {
                    "period": i,
                    "predicted_count": max(0, int(pred))
                }
                for i, pred in enumerate(predictions, start=len(data))
            ],
            "trend": "increasing" if model.coef_[0] > 0 else "decreasing",
            "confidence": float(confidence),
            "slope": float(model.coef_[0])
        }
