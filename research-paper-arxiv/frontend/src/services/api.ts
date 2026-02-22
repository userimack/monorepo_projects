import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

export interface Paper {
  id: string;
  arxiv_id: string;
  title: string;
  abstract: string;
  authors: string[];
  published_date: string;
  categories: string[];
  primary_category: string;
}

export interface Hypothesis {
  id?: string;
  type: string;
  hypothesis: string;
  novelty_score: number;
  feasibility_score: number;
  confidence_score: number;
  concepts?: string[];
  supporting_evidence?: any;
  generated_at?: string;
}

export interface Gap {
  gap_type: string;
  opportunity_score: number;
  [key: string]: any;
}

export const apiService = {
  // Paper endpoints
  async getPapers(limit = 20, offset = 0) {
    const response = await api.get('/api/v1/papers/', { params: { limit, offset } });
    return response.data;
  },

  async getPaper(id: string) {
    const response = await api.get(`/api/v1/papers/${id}`);
    return response.data;
  },

  // Search endpoints
  async semanticSearch(query: string, limit = 10, minSimilarity = 0.7) {
    const response = await api.post('/api/v1/semantic/search', {
      query,
      limit,
      min_similarity: minSimilarity,
    });
    return response.data;
  },

  async hybridSearch(query: string, limit = 10, semanticWeight = 0.7, textWeight = 0.3) {
    const response = await api.post('/api/v1/semantic/hybrid-search', {
      query,
      limit,
      semantic_weight: semanticWeight,
      text_weight: textWeight,
    });
    return response.data;
  },

  async findSimilarPapers(paperId: string, limit = 10) {
    const response = await api.post('/api/v1/semantic/similar', {
      paper_id: paperId,
      limit,
    });
    return response.data;
  },

  // Temporal analysis endpoints
  async getConceptEvolution(concept: string, interval = 'month') {
    const response = await api.post('/api/v1/temporal/concept-evolution', {
      concept,
      interval,
    });
    return response.data;
  },

  async getEmergingTopics(lookbackMonths = 6, growthThreshold = 1.5) {
    const response = await api.get('/api/v1/temporal/emerging-topics', {
      params: {
        lookback_months: lookbackMonths,
        growth_threshold: growthThreshold,
      },
    });
    return response.data;
  },

  async getResearchVelocity(months = 12) {
    const response = await api.get('/api/v1/temporal/research-velocity', {
      params: { months },
    });
    return response.data;
  },

  // Hypothesis engine endpoints
  async generateHypotheses(gapTypes?: string[], maxPerType = 5, minConfidence = 6.0) {
    const response = await api.post('/api/v1/hypothesis-engine/generate', {
      gap_types: gapTypes,
      max_per_type: maxPerType,
      min_confidence: minConfidence,
    });
    return response.data;
  },

  async getConceptGaps(domain?: string, minPapers = 5) {
    const response = await api.post('/api/v1/hypothesis-engine/gaps/concept', {
      domain,
      min_papers: minPapers,
    });
    return response.data;
  },

  async getTemporalGaps(lookbackMonths = 24) {
    const response = await api.get('/api/v1/hypothesis-engine/gaps/temporal', {
      params: { lookback_months: lookbackMonths },
    });
    return response.data;
  },

  async getAllGaps(includeTypes?: string[]) {
    const response = await api.get('/api/v1/hypothesis-engine/gaps/all', {
      params: { include_types: includeTypes?.join(',') },
    });
    return response.data;
  },

  async listHypotheses(limit = 20, minConfidence = 0.0, hypothesisType?: string) {
    const response = await api.get('/api/v1/hypothesis-engine/list', {
      params: {
        limit,
        min_confidence: minConfidence,
        hypothesis_type: hypothesisType,
      },
    });
    return response.data;
  },

  async storeHypothesis(hypothesis: Hypothesis) {
    const response = await api.post('/api/v1/hypothesis-engine/store', {
      hypothesis,
    });
    return response.data;
  },

  // Ingestion endpoints
  async ingestPapers(categories: string[], maxResults = 10) {
    const response = await api.post('/api/v1/ingest/arxiv', {
      categories,
      max_results: maxResults,
    });
    return response.data;
  },

  async getQueueStatus() {
    const response = await api.get('/api/v1/ingest/queue');
    return response.data;
  },

  // Health check
  async healthCheck() {
    const response = await api.get('/health');
    return response.data;
  },
};

export default apiService;
