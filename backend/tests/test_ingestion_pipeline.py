import pytest
import asyncio
from uuid import uuid4
from services.pdf_parser import PDFParser
from services.entity_extractor import EntityExtractor
from services.arxiv_fetcher import ArxivFetcher

@pytest.mark.asyncio
async def test_arxiv_fetcher():
    async with ArxivFetcher() as fetcher:
        papers = await fetcher.fetch_papers(
            categories=["cs.AI"],
            max_results=5
        )
        
        assert len(papers) > 0
        assert papers[0]['arxiv_id'] is not None
        assert papers[0]['title'] is not None
        print(f"✓ Fetched {len(papers)} papers from arXiv")

@pytest.mark.asyncio
async def test_pdf_parser():
    parser = PDFParser()
    
    sample_text = """
    Abstract
    This paper presents a novel approach to machine learning.
    
    1. Introduction
    Machine learning has revolutionized many fields.
    
    2. Methodology
    We propose a new neural network architecture.
    
    3. Experiments
    We evaluated our method on ImageNet dataset.
    
    4. Conclusion
    Our approach achieves state-of-the-art results.
    """
    
    sections = parser._extract_sections(sample_text)
    
    assert 'abstract' in sections
    assert 'introduction' in sections
    assert 'methodology' in sections
    print(f"✓ PDF parser extracted {len(sections)} sections")

@pytest.mark.asyncio
async def test_entity_extractor():
    extractor = EntityExtractor()
    await extractor.initialize()
    
    text = """
    We propose a Transformer-based model trained on ImageNet dataset.
    Our method achieves 95% accuracy using PyTorch framework.
    The approach outperforms previous methods on CIFAR-10.
    """
    
    entities = await extractor.extract_entities(text)
    
    assert 'methods' in entities
    assert 'datasets' in entities
    assert 'metrics' in entities
    assert 'tools' in entities
    
    print(f"✓ Extracted entities:")
    for entity_type, entity_list in entities.items():
        if entity_list:
            print(f"  - {entity_type}: {len(entity_list)} items")

@pytest.mark.asyncio
async def test_concept_extraction():
    extractor = EntityExtractor()
    await extractor.initialize()
    
    text = """
    Deep Learning and Neural Networks have transformed Computer Vision.
    Convolutional Neural Networks are widely used for Image Classification.
    """
    
    entities = await extractor.extract_entities(text)
    concepts = entities.get('concepts', [])
    
    assert len(concepts) > 0
    print(f"✓ Extracted {len(concepts)} concepts")

@pytest.mark.asyncio
async def test_method_extraction():
    extractor = EntityExtractor()
    await extractor.initialize()
    
    text = """
    We use the Transformer architecture and apply Attention mechanism.
    Our Random Forest algorithm achieves better results.
    """
    
    entities = await extractor.extract_entities(text)
    methods = entities.get('methods', [])
    
    assert len(methods) > 0
    print(f"✓ Extracted {len(methods)} methods")

@pytest.mark.asyncio
async def test_dataset_extraction():
    extractor = EntityExtractor()
    await extractor.initialize()
    
    text = """
    We trained on ImageNet dataset and evaluated on CIFAR-10.
    The model was also tested on COCO dataset.
    """
    
    entities = await extractor.extract_entities(text)
    datasets = entities.get('datasets', [])
    
    assert len(datasets) >= 2
    print(f"✓ Extracted {len(datasets)} datasets")

def test_citation_extraction():
    parser = PDFParser()
    
    text = """
    Previous work [1, 2, 3] has shown promising results.
    Smith et al., 2020 proposed a similar approach.
    """
    
    citations = parser.extract_citations(text)
    
    assert len(citations) > 0
    print(f"✓ Extracted {len(citations)} citations")

@pytest.mark.asyncio
async def test_full_pipeline_simulation():
    print("\n=== Testing Full Pipeline ===")
    
    async with ArxivFetcher() as fetcher:
        papers = await fetcher.fetch_papers(
            categories=["cs.AI"],
            max_results=1
        )
        
        if papers:
            paper = papers[0]
            print(f"✓ Fetched paper: {paper['title'][:50]}...")
            
            extractor = EntityExtractor()
            await extractor.initialize()
            
            text = paper.get('abstract', '')
            if text:
                entities = await extractor.extract_entities(text)
                
                total_entities = sum(len(e) for e in entities.values())
                print(f"✓ Extracted {total_entities} total entities from abstract")
                
                for entity_type, entity_list in entities.items():
                    if entity_list:
                        print(f"  - {entity_type}: {entity_list[:3]}")

if __name__ == "__main__":
    print("Running Research Nexus Pipeline Tests\n")
    
    asyncio.run(test_arxiv_fetcher())
    asyncio.run(test_pdf_parser())
    asyncio.run(test_entity_extractor())
    asyncio.run(test_concept_extraction())
    asyncio.run(test_method_extraction())
    asyncio.run(test_dataset_extraction())
    test_citation_extraction()
    asyncio.run(test_full_pipeline_simulation())
    
    print("\n✅ All tests passed!")
