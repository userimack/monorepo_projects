import spacy
from transformers import AutoTokenizer, AutoModel
import torch
import re
from typing import Dict, List, Tuple, Set
import logging
from collections import defaultdict

logger = logging.getLogger(__name__)

class EntityExtractor:
    def __init__(self):
        self.nlp = None
        self.scibert_tokenizer = None
        self.scibert_model = None
        self.entity_cache = {}
        
    async def initialize(self):
        try:
            self.nlp = spacy.load("en_core_web_sm")
            logger.info("Loaded spaCy model: en_core_web_sm")
        except OSError:
            logger.warning("spaCy model not found, downloading...")
            import subprocess
            subprocess.run(["python", "-m", "spacy", "download", "en_core_web_sm"])
            self.nlp = spacy.load("en_core_web_sm")
        
        try:
            self.scibert_tokenizer = AutoTokenizer.from_pretrained('allenai/scibert_scivocab_uncased')
            self.scibert_model = AutoModel.from_pretrained('allenai/scibert_scivocab_uncased')
            self.scibert_model.eval()
            logger.info("Loaded SciBERT model")
        except Exception as e:
            logger.warning(f"Could not load SciBERT: {e}. Will use spaCy only.")
    
    async def extract_entities(self, text: str, sections: Dict[str, str] = None) -> Dict[str, List[Dict]]:
        if not self.nlp:
            await self.initialize()
        
        entities = {
            'concepts': [],
            'methods': [],
            'datasets': [],
            'metrics': [],
            'tools': [],
            'organizations': [],
            'persons': [],
            'locations': []
        }
        
        entities['concepts'] = self._extract_concepts(text)
        entities['methods'] = self._extract_methods(text)
        entities['datasets'] = self._extract_datasets(text)
        entities['metrics'] = self._extract_metrics(text)
        entities['tools'] = self._extract_tools(text)
        
        spacy_entities = self._extract_spacy_entities(text)
        entities['organizations'] = spacy_entities['organizations']
        entities['persons'] = spacy_entities['persons']
        entities['locations'] = spacy_entities['locations']
        
        if sections:
            for section_name, section_text in sections.items():
                section_entities = self._extract_section_entities(section_text, section_name)
                for entity_type, entity_list in section_entities.items():
                    if entity_type in entities:
                        entities[entity_type].extend(entity_list)
        
        entities = self._deduplicate_entities(entities)
        entities = self._normalize_entities(entities)
        
        return entities
    
    def _extract_concepts(self, text: str) -> List[Dict]:
        concepts = []
        
        doc = self.nlp(text[:1000000])
        
        for chunk in doc.noun_chunks:
            if len(chunk.text.split()) >= 2 and len(chunk.text.split()) <= 5:
                if any(token.pos_ in ['NOUN', 'PROPN'] for token in chunk):
                    concepts.append({
                        'text': chunk.text,
                        'normalized': chunk.text.lower(),
                        'confidence': 0.7,
                        'type': 'concept'
                    })
        
        pattern_concepts = self._extract_pattern_based_concepts(text)
        concepts.extend(pattern_concepts)
        
        return concepts
    
    def _extract_pattern_based_concepts(self, text: str) -> List[Dict]:
        concepts = []
        
        patterns = [
            r'(?:using|propose|introduce|present|develop)\s+(?:a|an|the)?\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,4})',
            r'(?:based on|utilizing|employing)\s+(?:a|an|the)?\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,4})',
            r'([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,3})\s+(?:algorithm|method|approach|technique|model)',
        ]
        
        for pattern in patterns:
            matches = re.finditer(pattern, text)
            for match in matches:
                concept_text = match.group(1).strip()
                if len(concept_text.split()) >= 2:
                    concepts.append({
                        'text': concept_text,
                        'normalized': concept_text.lower(),
                        'confidence': 0.8,
                        'type': 'concept'
                    })
        
        return concepts
    
    def _extract_methods(self, text: str) -> List[Dict]:
        methods = []
        
        method_keywords = [
            'algorithm', 'method', 'approach', 'technique', 'framework',
            'model', 'architecture', 'system', 'procedure', 'protocol'
        ]
        
        patterns = [
            r'([A-Z][A-Za-z\s]+?)\s+(?:' + '|'.join(method_keywords) + r')',
            r'(?:' + '|'.join(method_keywords) + r')\s+called\s+([A-Z][A-Za-z\s]+)',
            r'([A-Z][A-Z]+)\s+(?:' + '|'.join(method_keywords) + r')',
        ]
        
        for pattern in patterns:
            matches = re.finditer(pattern, text)
            for match in matches:
                method_text = match.group(1).strip()
                if 2 <= len(method_text.split()) <= 6:
                    methods.append({
                        'text': method_text,
                        'normalized': method_text.lower(),
                        'confidence': 0.75,
                        'type': 'method'
                    })
        
        return methods
    
    def _extract_datasets(self, text: str) -> List[Dict]:
        datasets = []
        
        dataset_patterns = [
            r'([A-Z][A-Za-z0-9\-]+)\s+dataset',
            r'dataset\s+(?:called|named)\s+([A-Z][A-Za-z0-9\-]+)',
            r'(?:trained|evaluated|tested)\s+on\s+(?:the\s+)?([A-Z][A-Za-z0-9\-]+)',
        ]
        
        common_datasets = [
            'ImageNet', 'COCO', 'MNIST', 'CIFAR-10', 'CIFAR-100',
            'Pascal VOC', 'MS COCO', 'SQuAD', 'GLUE', 'SuperGLUE',
            'WikiText', 'Penn Treebank', 'Common Crawl'
        ]
        
        for pattern in dataset_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                dataset_text = match.group(1).strip()
                datasets.append({
                    'text': dataset_text,
                    'normalized': dataset_text.lower(),
                    'confidence': 0.8,
                    'type': 'dataset'
                })
        
        for dataset_name in common_datasets:
            if dataset_name.lower() in text.lower():
                datasets.append({
                    'text': dataset_name,
                    'normalized': dataset_name.lower(),
                    'confidence': 0.9,
                    'type': 'dataset'
                })
        
        return datasets
    
    def _extract_metrics(self, text: str) -> List[Dict]:
        metrics = []
        
        metric_patterns = [
            r'(accuracy|precision|recall|F1[- ]score|AUC|ROC)',
            r'(BLEU|ROUGE|METEOR|perplexity|cross[- ]entropy)',
            r'(mean\s+(?:absolute|squared)\s+error|MAE|MSE|RMSE)',
            r'(IoU|mAP|top[- ]\d+\s+accuracy)',
        ]
        
        for pattern in metric_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                metric_text = match.group(0).strip()
                metrics.append({
                    'text': metric_text,
                    'normalized': metric_text.lower(),
                    'confidence': 0.85,
                    'type': 'metric'
                })
        
        return metrics
    
    def _extract_tools(self, text: str) -> List[Dict]:
        tools = []
        
        tool_patterns = [
            r'(PyTorch|TensorFlow|Keras|scikit[- ]learn|spaCy)',
            r'(NLTK|Hugging\s+Face|OpenCV|Pandas|NumPy)',
            r'(Jupyter|Docker|Kubernetes|Git|GitHub)',
        ]
        
        for pattern in tool_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                tool_text = match.group(0).strip()
                tools.append({
                    'text': tool_text,
                    'normalized': tool_text.lower(),
                    'confidence': 0.9,
                    'type': 'tool'
                })
        
        return tools
    
    def _extract_spacy_entities(self, text: str) -> Dict[str, List[Dict]]:
        entities = {
            'organizations': [],
            'persons': [],
            'locations': []
        }
        
        doc = self.nlp(text[:1000000])
        
        for ent in doc.ents:
            entity_dict = {
                'text': ent.text,
                'normalized': ent.text.lower(),
                'confidence': 0.8,
                'label': ent.label_
            }
            
            if ent.label_ == 'ORG':
                entities['organizations'].append(entity_dict)
            elif ent.label_ == 'PERSON':
                entities['persons'].append(entity_dict)
            elif ent.label_ in ['GPE', 'LOC']:
                entities['locations'].append(entity_dict)
        
        return entities
    
    def _extract_section_entities(self, section_text: str, section_name: str) -> Dict[str, List[Dict]]:
        entities = defaultdict(list)
        
        if section_name in ['methodology', 'methods', 'approach']:
            methods = self._extract_methods(section_text)
            for method in methods:
                method['section'] = section_name
                entities['methods'].append(method)
        
        elif section_name in ['experiments', 'evaluation', 'results']:
            datasets = self._extract_datasets(section_text)
            metrics = self._extract_metrics(section_text)
            
            for dataset in datasets:
                dataset['section'] = section_name
                entities['datasets'].append(dataset)
            
            for metric in metrics:
                metric['section'] = section_name
                entities['metrics'].append(metric)
        
        return dict(entities)
    
    def _deduplicate_entities(self, entities: Dict[str, List[Dict]]) -> Dict[str, List[Dict]]:
        deduplicated = {}
        
        for entity_type, entity_list in entities.items():
            seen = set()
            unique_entities = []
            
            for entity in entity_list:
                normalized = entity['normalized']
                if normalized not in seen and len(normalized) > 2:
                    seen.add(normalized)
                    unique_entities.append(entity)
            
            deduplicated[entity_type] = unique_entities
        
        return deduplicated
    
    def _normalize_entities(self, entities: Dict[str, List[Dict]]) -> Dict[str, List[Dict]]:
        normalized = {}
        
        for entity_type, entity_list in entities.items():
            normalized_list = []
            
            for entity in entity_list:
                entity['normalized'] = entity['normalized'].strip()
                entity['normalized'] = re.sub(r'\s+', ' ', entity['normalized'])
                
                if entity['normalized']:
                    normalized_list.append(entity)
            
            normalized[entity_type] = normalized_list
        
        return normalized
    
    def get_entity_embeddings(self, entities: List[str]) -> torch.Tensor:
        if not self.scibert_model or not self.scibert_tokenizer:
            logger.warning("SciBERT not loaded, cannot generate embeddings")
            return None
        
        try:
            inputs = self.scibert_tokenizer(
                entities,
                padding=True,
                truncation=True,
                max_length=512,
                return_tensors="pt"
            )
            
            with torch.no_grad():
                outputs = self.scibert_model(**inputs)
                embeddings = outputs.last_hidden_state[:, 0, :]
            
            return embeddings
        except Exception as e:
            logger.error(f"Error generating embeddings: {e}")
            return None
    
    def extract_relationships(self, text: str, entities: Dict[str, List[Dict]]) -> List[Dict]:
        relationships = []
        
        doc = self.nlp(text[:1000000])
        
        for sent in doc.sents:
            sent_entities = []
            for entity_type, entity_list in entities.items():
                for entity in entity_list:
                    if entity['text'].lower() in sent.text.lower():
                        sent_entities.append({
                            'text': entity['text'],
                            'type': entity_type
                        })
            
            if len(sent_entities) >= 2:
                for i in range(len(sent_entities)):
                    for j in range(i + 1, len(sent_entities)):
                        relationships.append({
                            'source': sent_entities[i],
                            'target': sent_entities[j],
                            'context': sent.text,
                            'confidence': 0.6
                        })
        
        return relationships
