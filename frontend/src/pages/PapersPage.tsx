import { useState, useEffect } from 'react';
import { FileText } from 'lucide-react';
import apiService, { Paper } from '../services/api';

export default function PapersPage() {
  const [papers, setPapers] = useState<Paper[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadPapers();
  }, []);

  const loadPapers = async () => {
    try {
      const data = await apiService.getPapers(20, 0);
      setPapers(Array.isArray(data) ? data : []);
    } catch (error) {
      console.error('Error loading papers:', error);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-gray-900">Research Papers</h1>
        <p className="mt-2 text-gray-600">
          Browse ingested research papers from arXiv
        </p>
      </div>

      {loading ? (
        <div className="text-center py-12">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
          <p className="mt-4 text-gray-600">Loading papers...</p>
        </div>
      ) : papers.length === 0 ? (
        <div className="text-center py-12 bg-white rounded-lg shadow">
          <FileText className="mx-auto h-12 w-12 text-gray-400" />
          <h3 className="mt-2 text-sm font-medium text-gray-900">No papers yet</h3>
          <p className="mt-1 text-sm text-gray-500">
            Ingest papers from arXiv to get started
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          {papers.map((paper) => (
            <div key={paper.id} className="bg-white shadow rounded-lg p-6">
              <h3 className="text-lg font-semibold text-gray-900 mb-2">
                {paper.title}
              </h3>
              <p className="text-sm text-gray-600 mb-2">
                {paper.authors?.join(', ')}
              </p>
              <p className="text-sm text-gray-700 mb-3">
                {paper.abstract?.substring(0, 300)}...
              </p>
              <div className="flex items-center space-x-2">
                <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-blue-100 text-blue-800">
                  {paper.primary_category}
                </span>
                <span className="text-xs text-gray-500">
                  {new Date(paper.published_date).toLocaleDateString()}
                </span>
                <a
                  href={`https://arxiv.org/abs/${paper.arxiv_id}`}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-xs text-blue-600 hover:text-blue-800"
                >
                  View on arXiv →
                </a>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
