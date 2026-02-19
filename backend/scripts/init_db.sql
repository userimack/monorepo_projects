CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS pg_trgm;

CREATE TABLE IF NOT EXISTS papers (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    arxiv_id VARCHAR(50) UNIQUE,
    doi VARCHAR(255),
    title TEXT NOT NULL,
    abstract TEXT,
    published_date TIMESTAMP,
    updated_date TIMESTAMP,
    pdf_url TEXT,
    pdf_stored_path TEXT,
    categories TEXT[],
    primary_category VARCHAR(50),
    version INTEGER DEFAULT 1,
    ingestion_status VARCHAR(20) DEFAULT 'pending',
    ingestion_timestamp TIMESTAMP DEFAULT NOW(),
    processing_errors JSONB,
    metadata JSONB,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_papers_arxiv_id ON papers(arxiv_id);
CREATE INDEX IF NOT EXISTS idx_papers_published_date ON papers(published_date DESC);
CREATE INDEX IF NOT EXISTS idx_papers_categories ON papers USING GIN(categories);
CREATE INDEX IF NOT EXISTS idx_papers_status ON papers(ingestion_status);
CREATE INDEX IF NOT EXISTS idx_papers_title_trgm ON papers USING gin(title gin_trgm_ops);

CREATE TABLE IF NOT EXISTS authors (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL,
    normalized_name VARCHAR(255),
    semantic_scholar_id VARCHAR(50),
    orcid VARCHAR(50),
    affiliations JSONB,
    h_index INTEGER,
    citation_count INTEGER,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_authors_normalized_name ON authors(normalized_name);
CREATE INDEX IF NOT EXISTS idx_authors_ss_id ON authors(semantic_scholar_id);

CREATE TABLE IF NOT EXISTS paper_authors (
    paper_id UUID REFERENCES papers(id) ON DELETE CASCADE,
    author_id UUID REFERENCES authors(id) ON DELETE CASCADE,
    author_position INTEGER,
    is_corresponding BOOLEAN DEFAULT FALSE,
    PRIMARY KEY (paper_id, author_id)
);

CREATE TABLE IF NOT EXISTS citations (
    citing_paper_id UUID REFERENCES papers(id) ON DELETE CASCADE,
    cited_paper_id UUID REFERENCES papers(id) ON DELETE CASCADE,
    citation_context TEXT,
    section VARCHAR(100),
    sentiment VARCHAR(20),
    PRIMARY KEY (citing_paper_id, cited_paper_id)
);

CREATE TABLE IF NOT EXISTS extracted_entities (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    paper_id UUID REFERENCES papers(id) ON DELETE CASCADE,
    entity_type VARCHAR(50) NOT NULL,
    entity_text TEXT NOT NULL,
    normalized_form TEXT,
    confidence FLOAT,
    context TEXT,
    section VARCHAR(100),
    metadata JSONB
);

CREATE INDEX IF NOT EXISTS idx_entities_paper_id ON extracted_entities(paper_id);
CREATE INDEX IF NOT EXISTS idx_entities_type ON extracted_entities(entity_type);
CREATE INDEX IF NOT EXISTS idx_entities_normalized ON extracted_entities(normalized_form);

CREATE TABLE IF NOT EXISTS ingestion_queue (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    source VARCHAR(50) NOT NULL,
    source_id VARCHAR(255) NOT NULL,
    priority INTEGER DEFAULT 5,
    retry_count INTEGER DEFAULT 0,
    max_retries INTEGER DEFAULT 3,
    status VARCHAR(20) DEFAULT 'pending',
    error_message TEXT,
    scheduled_at TIMESTAMP DEFAULT NOW(),
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    metadata JSONB
);

CREATE INDEX IF NOT EXISTS idx_queue_status_priority ON ingestion_queue(status, priority DESC, scheduled_at);

CREATE TABLE IF NOT EXISTS dead_letter_queue (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    original_job_id UUID,
    source VARCHAR(50),
    source_id VARCHAR(255),
    error_message TEXT,
    failed_at TIMESTAMP DEFAULT NOW(),
    metadata JSONB
);

CREATE TABLE IF NOT EXISTS hypotheses (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    type VARCHAR(50),
    title TEXT,
    statement TEXT,
    rationale TEXT,
    evidence JSONB,
    suggested_experiment TEXT,
    required_expertise TEXT[],
    estimated_timeline VARCHAR(50),
    estimated_cost VARCHAR(20),
    novelty_score FLOAT,
    testability_score FLOAT,
    feasibility_score FLOAT,
    overall_score FLOAT,
    generated_at TIMESTAMP DEFAULT NOW(),
    source_papers TEXT[],
    metadata JSONB
);

CREATE INDEX IF NOT EXISTS idx_hypotheses_type ON hypotheses(type);
CREATE INDEX IF NOT EXISTS idx_hypotheses_score ON hypotheses(overall_score DESC);
