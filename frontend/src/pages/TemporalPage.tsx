import { useState } from 'react';
import { TrendingUp } from 'lucide-react';

export default function TemporalPage() {
  const [concept, setConcept] = useState('');

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-gray-900">Temporal Analysis</h1>
        <p className="mt-2 text-gray-600">
          Track concept evolution and identify emerging research trends
        </p>
      </div>

      <div className="bg-white shadow rounded-lg p-6">
        <h2 className="text-lg font-semibold text-gray-900 mb-4">
          Concept Evolution
        </h2>
        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Enter Concept
            </label>
            <input
              type="text"
              value={concept}
              onChange={(e) => setConcept(e.target.value)}
              placeholder="e.g., transformers"
              className="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500"
            />
          </div>
          <button className="bg-blue-600 text-white px-6 py-2 rounded-md hover:bg-blue-700">
            Analyze Evolution
          </button>
        </div>
      </div>

      <div className="bg-white shadow rounded-lg p-6">
        <h2 className="text-lg font-semibold text-gray-900 mb-4">
          Emerging Topics
        </h2>
        <div className="text-center py-8 text-gray-500">
          <TrendingUp className="mx-auto h-12 w-12 text-gray-400 mb-2" />
          <p>Emerging topics will appear here</p>
        </div>
      </div>
    </div>
  );
}
