import { Routes, Route } from 'react-router-dom'
import Layout from './components/Layout'
import Dashboard from './pages/Dashboard'
import SearchPage from './pages/SearchPage'
import HypothesesPage from './pages/HypothesesPage'
import TemporalPage from './pages/TemporalPage'
import PapersPage from './pages/PapersPage'

function App() {
  return (
    <Layout>
      <Routes>
        <Route path="/" element={<Dashboard />} />
        <Route path="/search" element={<SearchPage />} />
        <Route path="/hypotheses" element={<HypothesesPage />} />
        <Route path="/temporal" element={<TemporalPage />} />
        <Route path="/papers" element={<PapersPage />} />
      </Routes>
    </Layout>
  )
}

export default App
