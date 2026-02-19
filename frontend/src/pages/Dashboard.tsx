import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { 
  Search, 
  Lightbulb, 
  TrendingUp, 
  FileText,
  ArrowRight,
  Activity
} from 'lucide-react';
import apiService from '../services/api';

export default function Dashboard() {
  const [stats, setStats] = useState({
    totalPapers: 0,
    queuedJobs: 0,
    hypotheses: 0,
    loading: true
  });

  useEffect(() => {
    loadStats();
  }, []);

  const loadStats = async () => {
    try {
      const papersData = await apiService.getPapers(1000, 0);
      const queueData = await apiService.getQueueStatus();
      const hypothesesData = await apiService.listHypotheses(100);
      
      setStats({
        totalPapers: Array.isArray(papersData) ? papersData.length : 0,
        queuedJobs: queueData.queue_stats?.pending || 0,
        hypotheses: hypothesesData.count || 0,
        loading: false
      });
    } catch (error) {
      console.error('Error loading stats:', error);
      setStats(prev => ({ ...prev, loading: false }));
    }
  };

  const features = [
    {
      name: 'Semantic Search',
      description: 'Search papers by meaning, not just keywords. Find relevant research using AI-powered semantic understanding.',
      icon: Search,
      href: '/search',
      color: 'bg-blue-500'
    },
    {
      name: 'Hypothesis Generation',
      description: 'Automatically discover research gaps and generate novel hypotheses with confidence scoring.',
      icon: Lightbulb,
      href: '/hypotheses',
      color: 'bg-yellow-500'
    },
    {
      name: 'Temporal Analysis',
      description: 'Track concept evolution, identify emerging topics, and predict future research trends.',
      icon: TrendingUp,
      href: '/temporal',
      color: 'bg-green-500'
    },
    {
      name: 'Paper Explorer',
      description: 'Browse ingested papers, view citations, and explore the knowledge graph.',
      icon: FileText,
      href: '/papers',
      color: 'bg-purple-500'
    }
  ];

  return (
    <div className="space-y-8">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold text-gray-900">
          Welcome to Research Nexus
        </h1>
        <p className="mt-2 text-lg text-gray-600">
          AI-powered research analysis, semantic search, and hypothesis generation
        </p>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
        <div className="bg-white overflow-hidden shadow rounded-lg">
          <div className="p-5">
            <div className="flex items-center">
              <div className="flex-shrink-0">
                <FileText className="h-6 w-6 text-gray-400" />
              </div>
              <div className="ml-5 w-0 flex-1">
                <dl>
                  <dt className="text-sm font-medium text-gray-500 truncate">
                    Total Papers
                  </dt>
                  <dd className="text-2xl font-semibold text-gray-900">
                    {stats.loading ? '...' : stats.totalPapers}
                  </dd>
                </dl>
              </div>
            </div>
          </div>
        </div>

        <div className="bg-white overflow-hidden shadow rounded-lg">
          <div className="p-5">
            <div className="flex items-center">
              <div className="flex-shrink-0">
                <Activity className="h-6 w-6 text-gray-400" />
              </div>
              <div className="ml-5 w-0 flex-1">
                <dl>
                  <dt className="text-sm font-medium text-gray-500 truncate">
                    Queue Jobs
                  </dt>
                  <dd className="text-2xl font-semibold text-gray-900">
                    {stats.loading ? '...' : stats.queuedJobs}
                  </dd>
                </dl>
              </div>
            </div>
          </div>
        </div>

        <div className="bg-white overflow-hidden shadow rounded-lg">
          <div className="p-5">
            <div className="flex items-center">
              <div className="flex-shrink-0">
                <Lightbulb className="h-6 w-6 text-gray-400" />
              </div>
              <div className="ml-5 w-0 flex-1">
                <dl>
                  <dt className="text-sm font-medium text-gray-500 truncate">
                    Hypotheses
                  </dt>
                  <dd className="text-2xl font-semibold text-gray-900">
                    {stats.loading ? '...' : stats.hypotheses}
                  </dd>
                </dl>
              </div>
            </div>
          </div>
        </div>

        <div className="bg-white overflow-hidden shadow rounded-lg">
          <div className="p-5">
            <div className="flex items-center">
              <div className="flex-shrink-0">
                <TrendingUp className="h-6 w-6 text-gray-400" />
              </div>
              <div className="ml-5 w-0 flex-1">
                <dl>
                  <dt className="text-sm font-medium text-gray-500 truncate">
                    System Status
                  </dt>
                  <dd className="text-2xl font-semibold text-green-600">
                    Active
                  </dd>
                </dl>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Features Grid */}
      <div>
        <h2 className="text-2xl font-bold text-gray-900 mb-4">
          Explore Features
        </h2>
        <div className="grid grid-cols-1 gap-6 sm:grid-cols-2">
          {features.map((feature) => {
            const Icon = feature.icon;
            return (
              <Link
                key={feature.name}
                to={feature.href}
                className="bg-white overflow-hidden shadow rounded-lg hover:shadow-lg transition-shadow"
              >
                <div className="p-6">
                  <div className="flex items-center">
                    <div className={`flex-shrink-0 ${feature.color} rounded-md p-3`}>
                      <Icon className="h-6 w-6 text-white" />
                    </div>
                    <div className="ml-4 flex-1">
                      <h3 className="text-lg font-medium text-gray-900">
                        {feature.name}
                      </h3>
                    </div>
                    <ArrowRight className="h-5 w-5 text-gray-400" />
                  </div>
                  <p className="mt-4 text-sm text-gray-500">
                    {feature.description}
                  </p>
                </div>
              </Link>
            );
          })}
        </div>
      </div>

      {/* Quick Actions */}
      <div className="bg-blue-50 border border-blue-200 rounded-lg p-6">
        <h3 className="text-lg font-medium text-gray-900 mb-4">
          Quick Actions
        </h3>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <Link
            to="/search"
            className="bg-white px-4 py-3 rounded-md shadow-sm hover:shadow-md transition-shadow text-center"
          >
            <Search className="h-6 w-6 mx-auto text-blue-600 mb-2" />
            <span className="text-sm font-medium text-gray-900">
              Search Papers
            </span>
          </Link>
          <Link
            to="/hypotheses"
            className="bg-white px-4 py-3 rounded-md shadow-sm hover:shadow-md transition-shadow text-center"
          >
            <Lightbulb className="h-6 w-6 mx-auto text-yellow-600 mb-2" />
            <span className="text-sm font-medium text-gray-900">
              Generate Hypotheses
            </span>
          </Link>
          <Link
            to="/temporal"
            className="bg-white px-4 py-3 rounded-md shadow-sm hover:shadow-md transition-shadow text-center"
          >
            <TrendingUp className="h-6 w-6 mx-auto text-green-600 mb-2" />
            <span className="text-sm font-medium text-gray-900">
              View Trends
            </span>
          </Link>
        </div>
      </div>
    </div>
  );
}
