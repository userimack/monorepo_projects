# Research Nexus - Frontend UI

Modern React + TypeScript frontend for the Research Nexus AI system.

## Tech Stack

- **React 18** - UI library
- **TypeScript** - Type safety
- **Vite** - Build tool and dev server
- **TailwindCSS** - Styling
- **React Router** - Navigation
- **Axios** - API client
- **Recharts** - Data visualization
- **Lucide React** - Icons
- **Radix UI** - Accessible components

## Features

### 1. Dashboard
- System overview and statistics
- Quick access to all features
- Recent hypotheses and papers

### 2. Semantic Search
- Search papers by meaning, not keywords
- Hybrid search (semantic + text)
- Similar paper discovery
- Advanced filters

### 3. Hypothesis Explorer
- Browse generated hypotheses
- Filter by type, confidence, novelty
- View supporting evidence
- Generate new hypotheses

### 4. Temporal Analysis
- Concept evolution charts
- Emerging topics detection
- Research velocity metrics
- Trend predictions

### 5. Paper Browser
- Browse ingested papers
- View citations and relationships
- Download PDFs
- Explore knowledge graph

## Setup

### Prerequisites
- Node.js 18+ and npm
- Backend API running on http://localhost:8000

### Installation

```bash
# Navigate to frontend directory
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

The UI will be available at http://localhost:3000

### Build for Production

```bash
# Build optimized production bundle
npm run build

# Preview production build
npm run preview
```

## Project Structure

```
frontend/
├── src/
│   ├── components/       # Reusable UI components
│   │   ├── Layout.tsx    # Main layout with navigation
│   │   ├── SearchBar.tsx # Search input component
│   │   ├── PaperCard.tsx # Paper display card
│   │   └── ...
│   ├── pages/            # Page components
│   │   ├── Dashboard.tsx
│   │   ├── SearchPage.tsx
│   │   ├── HypothesesPage.tsx
│   │   ├── TemporalPage.tsx
│   │   └── PapersPage.tsx
│   ├── services/         # API integration
│   │   └── api.ts        # API client and types
│   ├── hooks/            # Custom React hooks
│   ├── types/            # TypeScript type definitions
│   ├── utils/            # Utility functions
│   ├── App.tsx           # Main app component
│   ├── main.tsx          # Entry point
│   └── index.css         # Global styles
├── public/               # Static assets
├── index.html            # HTML template
├── package.json          # Dependencies
├── tsconfig.json         # TypeScript config
├── vite.config.ts        # Vite config
└── tailwind.config.js    # Tailwind config
```

## API Integration

The frontend connects to the backend API at `http://localhost:8000` by default.

### Available API Methods

```typescript
import apiService from './services/api';

// Search
await apiService.semanticSearch('transformers', 10, 0.7);
await apiService.hybridSearch('deep learning', 10);

// Hypotheses
await apiService.generateHypotheses(['concept', 'temporal'], 5, 7.0);
await apiService.listHypotheses(20, 6.0);

// Temporal Analysis
await apiService.getConceptEvolution('transformers', 'month');
await apiService.getEmergingTopics(6, 1.5);

// Papers
await apiService.getPapers(20, 0);
await apiService.getPaper('paper-id');

// Gaps
await apiService.getAllGaps(['concept', 'temporal']);
```

## Environment Variables

Create a `.env` file in the frontend directory:

```env
VITE_API_URL=http://localhost:8000
```

## Development

### Running Tests
```bash
npm test
```

### Linting
```bash
npm run lint
```

### Type Checking
```bash
npx tsc --noEmit
```

## Features to Implement

### Phase 4.1 - Core UI (Current)
- ✅ Project structure
- ✅ API service layer
- ✅ Routing setup
- ⏳ Layout component
- ⏳ Dashboard page
- ⏳ Search page
- ⏳ Hypotheses page

### Phase 4.2 - Visualizations
- ⏳ Concept evolution charts
- ⏳ Citation network graphs
- ⏳ Temporal trend visualizations
- ⏳ Gap analysis charts

### Phase 4.3 - Advanced Features
- ⏳ Real-time updates
- ⏳ Export functionality
- ⏳ User preferences
- ⏳ Dark mode
- ⏳ Responsive design

## UI Components

### Layout
Main application layout with:
- Top navigation bar
- Sidebar menu
- Content area
- Footer

### SearchBar
Semantic search input with:
- Auto-complete
- Search history
- Advanced filters
- Search type selector

### PaperCard
Paper display card showing:
- Title and authors
- Abstract preview
- Categories
- Citation count
- Similarity score

### HypothesisCard
Hypothesis display with:
- Hypothesis text
- Type badge
- Confidence/novelty/feasibility scores
- Supporting evidence
- Action buttons

### Charts
Data visualizations:
- Line charts for trends
- Bar charts for comparisons
- Network graphs for citations
- Scatter plots for clusters

## Styling

Using TailwindCSS with custom theme:
- Primary color: Blue (#3B82F6)
- Modern, clean design
- Responsive layouts
- Accessible components
- Dark mode support

## Browser Support

- Chrome/Edge (latest)
- Firefox (latest)
- Safari (latest)

## Contributing

1. Follow TypeScript best practices
2. Use functional components with hooks
3. Maintain type safety
4. Write accessible HTML
5. Follow existing code style

## License

Part of the Research Nexus AI project.
