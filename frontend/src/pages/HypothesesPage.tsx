import { useState, useEffect } from 'react';
import { Lightbulb, Sparkles } from 'lucide-react';
import apiService, { Hypothesis } from '../services/api';

export default function HypothesesPage() {
  const [hypotheses, setHypotheses] = useState<Hypothesis[]>([]);
  const [loading, setLoading] = useState(false);
  const [generating, setGenerating] = useState(false);

  useEffect(() => {
    loadHypotheses();
  }, []);

  const loadHypotheses = async () => {
    setLoading(true);
    try {
      const data = await apiService.listHypotheses(20, 6.0);
      setHypotheses(data.hypotheses || []);
    } catch (error) {
      console.error('Error loading hypotheses:', error);
    } finally {
      setLoading(false);
    }
  };

  const generateHypotheses = async () => {
    setGenerating(true);
    try {
      await apiService.generateHypotheses(['concept', 'temporal'], 5, 7.0);
      await loadHypotheses();
    } catch (error) {
      console.error('Error generating hypotheses:', error);
    } finally {
      setGenerating(false);
    }
  };

  const getTypeColor = (type: string) => {
    const colors: Record<string, string> = {
      concept_combination: 'bg-blue-100 text-blue-800',
      methodological_application: 'bg-green-100 text-green-800',
      concept_revival: 'bg-purple-100 text-purple-800',
      cross_domain_transfer: 'bg-yellow-100 text-yellow-800',
      citation_bridge: 'bg-pink-100 text-pink-800',
    };
    return colors[type] || 'bg-gray-100 text-gray-800';
  };

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-start">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Research Hypotheses</h1>
          <p className="mt-2 text-gray-600">
            AI-generated research hypotheses from detected knowledge gaps
          </p>
        </div>
        <button
          onClick={generateHypotheses}
          disabled={generating}
          className="bg-blue-600 text-white px-6 py-3 rounded-md hover:bg-blue-700 disabled:bg-gray-400 transition-colors flex items-center"
        >
          <Sparkles className="h-5 w-5 mr-2" />
          {generating ? 'Generating...' : 'Generate New'}
        </button>
      </div>

      {loading ? (
        <div className="text-center py-12">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
          <p className="mt-4 text-gray-600">Loading hypotheses...</p>
        </div>
      ) : hypotheses.length === 0 ? (
        <div className="text-center py-12 bg-white rounded-lg shadow">
          <Lightbulb className="mx-auto h-12 w-12 text-gray-400" />
          <h3 className="mt-2 text-sm font-medium text-gray-900">No hypotheses yet</h3>
          <p className="mt-1 text-sm text-gray-500">
            Generate hypotheses to discover research opportunities
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          {hypotheses.map((hypothesis, index) => (
            <div key={hypothesis.id || index} className="bg-white shadow rounded-lg p-6">
              <div className="flex items-start justify-between mb-3">
                <span className={`inline-flex items-center px-3 py-1 rounded-full text-xs font-medium ${getTypeColor(hypothesis.type)}`}>
                  {hypothesis.type.replace(/_/g, ' ')}
                </span>
                <div className="flex space-x-4 text-sm">
                  <div className="text-center">
                    <div className="text-lg font-semibold text-blue-600">
                      {hypothesis.novelty_score.toFixed(1)}
                    </div>
                    <div className="text-xs text-gray-500">Novelty</div>
                  </div>
                  <div className="text-center">
                    <div className="text-lg font-semibold text-green-600">
                      {hypothesis.feasibility_score.toFixed(1)}
                    </div>
                    <div className="text-xs text-gray-500">Feasibility</div>
                  </div>
                  <div className="text-center">
                    <div className="text-lg font-semibold text-purple-600">
                      {hypothesis.confidence_score.toFixed(1)}
                    </div>
                    <div className="text-xs text-gray-500">Confidence</div>
                  </div>
                </div>
              </div>
              <p className="text-gray-800 leading-relaxed">{hypothesis.hypothesis}</p>
              {hypothesis.concepts && hypothesis.concepts.length > 0 && (
                <div className="mt-4 flex flex-wrap gap-2">
                  {hypothesis.concepts.map((concept, i) => (
                    <span key={i} className="inline-flex items-center px-2.5 py-0.5 rounded-md text-xs font-medium bg-gray-100 text-gray-800">
                      {concept}
                    </span>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
