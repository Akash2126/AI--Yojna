import json
import os
import numpy as np
from typing import List, Dict, Optional, Any
import re

try:
    import faiss
    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False
    print("FAISS not available. Using keyword-based search fallback.")

try:
    from sentence_transformers import SentenceTransformer
    SENTENCE_TRANSFORMERS_AVAILABLE = True
except ImportError:
    SENTENCE_TRANSFORMERS_AVAILABLE = False
    print("SentenceTransformers not available. Using TF-IDF fallback.")


class RAGPipeline:
    """
    Retrieval-Augmented Generation pipeline using FAISS for semantic search.
    Falls back to keyword search if FAISS/embeddings are unavailable.
    """

    def __init__(self):
        self.schemes = self._load_schemes()
        self.index = None
        self.embeddings = None
        self.model = None

        if FAISS_AVAILABLE and TORCH_AVAILABLE:
            self._build_faiss_index()
        else:
            print("Using keyword search fallback for RAG pipeline.")

    def _load_schemes(self) -> List[Dict]:
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        data_path = os.path.join(base_dir, "data", "schemes.json")

        try:
            with open(data_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except FileNotFoundError:
            return []

    def _create_scheme_text(self, scheme: Dict) -> str:
        """Create searchable text representation of a scheme"""
        parts = [
            scheme.get("scheme_name", ""),
            scheme.get("category", ""),
            scheme.get("description", ""),
            scheme.get("benefits", ""),
            scheme.get("state", ""),
            " ".join(scheme.get("occupation", [])),
            " ".join(scheme.get("tags", [])),
        ]
        return " | ".join(filter(None, parts))

    def _build_faiss_index(self):
        """Build FAISS index from scheme embeddings"""
        try:
            print("Loading Torch SentenceTransformer model...")
            self.model = torch.hub.load('sentence-transformers/all-MiniLM-L6-v2', 'sentence_transformer')

            scheme_texts = [self._create_scheme_text(s) for s in self.schemes]
            print(f"Encoding {len(scheme_texts)} schemes...")
            self.embeddings = self.model.encode(scheme_texts, show_progress_bar=False)

            # Normalize embeddings for cosine similarity
            norms = np.linalg.norm(self.embeddings, axis=1, keepdims=True)
            self.embeddings = self.embeddings / (norms + 1e-10)

            # Build FAISS index
            dimension = self.embeddings.shape[1]
            self.index = faiss.IndexFlatIP(dimension)  # Inner product = cosine for normalized vectors
            self.index.add(self.embeddings.astype(np.float32))
            print(f"FAISS index built with {self.index.ntotal} vectors (dim={dimension})")

        except Exception as e:
            print(f"Failed to build FAISS index: {e}")
            self.index = None
            self.model = None

    def search(
        self,
        query: str,
        user_profile: Optional[Dict] = None,
        top_k: int = 5
    ) -> List[Dict]:
        """
        Search for relevant schemes using FAISS or keyword fallback.
        Optionally filter by user profile constraints.
        """
        # Ensure query is never None - provide default empty string
        if query is None:
            query = ""
        
        if self.index is not None and self.model is not None:
            results = self._faiss_search(query, top_k * 2)
        else:
            results = self._keyword_search(query, top_k * 2)

        # Ensure results is never None
        if results is None:
            results = []

        # Apply profile-based post-filtering if profile provided
        if user_profile:
            results = self._apply_profile_filter(results, user_profile)

        return (results[:top_k]) if results else []

    def _faiss_search(self, query: str, top_k: int) -> List[Dict]:
        """Semantic search using FAISS"""
        try:
            query_embedding = self.model.encode([query])
            norm = np.linalg.norm(query_embedding)
            query_embedding = query_embedding / (norm + 1e-10)

            scores, indices = self.index.search(query_embedding.astype(np.float32), top_k)

            results = []
            for score, idx in zip(scores[0], indices[0]):
                if idx < len(self.schemes):
                    scheme_copy = self.schemes[idx].copy()
                    scheme_copy["relevance_score"] = float(score)
                    results.append(scheme_copy)

            return results
        except Exception as e:
            print(f"FAISS search error: {e}")
            return self._keyword_search(query, top_k)

    def _keyword_search(self, query: str, top_k: int) -> List[Dict]:
        """TF-IDF inspired keyword search fallback"""
        query_words = set(re.findall(r'\b\w+\b', query.lower()))

        scored_schemes = []
        for scheme in self.schemes:
            scheme_text = self._create_scheme_text(scheme).lower()
            scheme_words = set(re.findall(r'\b\w+\b', scheme_text))

            # Calculate overlap score
            overlap = len(query_words.intersection(scheme_words))
            total_query_words = len(query_words) if query_words else 1
            score = overlap / total_query_words

            # Bonus for name/category matches
            name_words = set(scheme.get("scheme_name", "").lower().split())
            tag_words = set(" ".join(scheme.get("tags", [])).lower().split())

            if query_words.intersection(name_words):
                score += 0.3
            if query_words.intersection(tag_words):
                score += 0.2

            if score > 0:
                scheme_copy = scheme.copy()
                scheme_copy["relevance_score"] = round(score, 4)
                scored_schemes.append(scheme_copy)

        scored_schemes.sort(key=lambda x: x["relevance_score"], reverse=True)

        # If no matches, return top schemes
        if not scored_schemes:
            return [dict(s, relevance_score=0.0) for s in self.schemes[:top_k]]

        return scored_schemes[:top_k]

    def _apply_profile_filter(self, schemes: List[Dict], profile: Dict) -> List[Dict]:
        """Soft-filter schemes based on user profile (boost matching ones)"""
        age = profile.get("age", 0)
        income = profile.get("income", 0)
        state = profile.get("state", "").lower()
        occupation = profile.get("occupation", "").lower()

        for scheme in schemes:
            boost = 0.0

            # Age match
            if scheme.get("min_age", 0) <= age <= scheme.get("max_age", 120):
                boost += 0.1

            # Income match
            if income <= scheme.get("income_limit", float('inf')):
                boost += 0.1

            # State match
            scheme_state = scheme.get("state", "all").lower()
            if scheme_state == "all" or scheme_state == state:
                boost += 0.05

            # Occupation match
            scheme_occupations = [o.lower() for o in scheme.get("occupation", [])]
            if occupation in scheme_occupations:
                boost += 0.15

            scheme["relevance_score"] = scheme.get("relevance_score", 0) + boost

        schemes.sort(key=lambda x: x.get("relevance_score", 0), reverse=True)
        return schemes

    def get_similar_schemes(self, scheme_id: int, top_k: int = 3) -> List[Dict]:
        """Find schemes similar to a given scheme"""
        target_scheme = next((s for s in self.schemes if s.get("id") == scheme_id), None)
        if not target_scheme:
            return []

        query = self._create_scheme_text(target_scheme)
        results = self.search(query, top_k=top_k + 1)

        # Remove the target scheme from results
        return [s for s in results if s.get("id") != scheme_id][:top_k]

    def rebuild_index(self) -> Dict[str, Any]:
        """
        Rebuild the FAISS index by reloading schemes from disk.
        This can be called after the dataset is updated.
        
        Returns:
            Dict with status and statistics
        """
        try:
            print("Rebuilding FAISS index...")
            
            # Reload schemes from disk
            self.schemes = self._load_schemes()
            
            if not self.schemes:
                return {
                    "status": "error",
                    "message": "No schemes found to index"
                }
            
            # Rebuild FAISS index
            self._build_faiss_index()
            
            return {
                "status": "success",
                "total_schemes": len(self.schemes),
                "index_dimension": self.embeddings.shape[1] if self.embeddings is not None else 0,
                "message": "FAISS index rebuilt successfully"
            }
            
        except Exception as e:
            print(f"Error rebuilding index: {e}")
            return {
                "status": "error",
                "message": str(e)
            }
