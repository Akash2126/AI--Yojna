"""
Government Scheme Scraper
Scrapes scheme data from various Indian government websites.

Usage: python scraper/scraper.py

This script will:
1. Scrape schemes from official government portals
2. Normalize data to match existing schema
3. Merge with existing schemes (avoid duplicates)
4. Rebuild FAISS embeddings automatically
"""

import json
import time
import os
import re
import sys
from datetime import datetime
from typing import List, Dict, Optional, Set
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    import requests
    from bs4 import BeautifulSoup
    SCRAPING_AVAILABLE = True
except ImportError:
    SCRAPING_AVAILABLE = False
    print("ERROR: Install requests and beautifulsoup4 for scraping:")
    print("  pip install requests beautifulsoup4")


# Target websites for scraping
TARGET_SOURCES = [
    {
        "name": "india.gov.in",
        "base_url": "https://www.india.gov.in",
        "schemes_url": "https://www.india.gov.in/my-government/schemes",
    },
    {
        "name": "mygov.in",
        "base_url": "https://www.mygov.in",
        "schemes_url": "https://www.mygov.in/shop/scheme",
    },
    {
        "name": "data.gov.in",
        "base_url": "https://data.gov.in",
        "schemes_url": "https://data.gov.in/resources",
    },
]


class GovSchemeScraper:
    """Scraper for Indian government scheme websites"""

    HEADERS = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
        "Accept-Language": "en-IN,en;q=0.9,en-US;q=0.8",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "none",
        "Sec-Fetch-User": "?1",
        "Cache-Control": "max-age=0",
    }

    def __init__(self):
        if not SCRAPING_AVAILABLE:
            raise ImportError("requests and beautifulsoup4 are required for scraping")

        self.session = requests.Session()
        self.session.headers.update(self.HEADERS)
        self.scraped_schemes: List[Dict] = []
        self.failed_sources: List[str] = []
        
        # Get base directory
        self.base_dir = Path(__file__).parent.parent.absolute()
        self.data_dir = self.base_dir / "data"
        self.schemes_file = self.data_dir / "schemes.json"
        
        # Load existing schemes for merging
        self.existing_schemes = self._load_existing_schemes()
        self.existing_names: Set[str] = set(
            s.get("scheme_name", "").lower().strip() 
            for s in self.existing_schemes 
            if s.get("scheme_name")
        )
        print(f"Loaded {len(self.existing_schemes)} existing schemes")

    def _load_existing_schemes(self) -> List[Dict]:
        """Load existing schemes from JSON file"""
        if self.schemes_file.exists():
            try:
                with open(self.schemes_file, "r", encoding="utf-8") as f:
                    schemes = json.load(f)
                    print(f"✓ Loaded {len(schemes)} existing schemes from {self.schemes_file}")
                    return schemes
            except json.JSONDecodeError as e:
                print(f"Warning: Could not parse existing schemes.json: {e}")
                return []
        return []

    def _save_schemes(self, schemes: List[Dict]) -> None:
        """Save schemes to JSON file"""
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        with open(self.schemes_file, "w", encoding="utf-8") as f:
            json.dump(schemes, f, indent=2, ensure_ascii=False)
        
        print(f"✓ Saved {len(schemes)} schemes to {self.schemes_file}")

    def _make_request(self, url: str, timeout: int = 15) -> Optional[requests.Response]:
        """Make HTTP request with error handling"""
        try:
            response = self.session.get(url, timeout=timeout)
            response.raise_for_status()
            return response
        except requests.exceptions.Timeout:
            print(f"  ⚠ Timeout fetching {url}")
        except requests.exceptions.HTTPError as e:
            print(f"  ⚠ HTTP error for {url}: {e}")
        except requests.exceptions.RequestException as e:
            print(f"  ⚠ Request failed for {url}: {e}")
        return None

    # ==================== SCRAPING METHODS ====================
    
    def scrape_india_gov(self) -> List[Dict]:
        """Scrape schemes from india.gov.in"""
        schemes = []
        url = "https://www.india.gov.in/my-government/schemes"
        
        print("\n🔍 Scraping india.gov.in...")
        
        try:
            response = self._make_request(url)
            if not response:
                self.failed_sources.append("india.gov.in")
                return schemes
                
            soup = BeautifulSoup(response.content, "html.parser")
            
            # Find all scheme links/cards
            # Look for common patterns in government websites
            scheme_elements = soup.find_all("a", href=True)
            
            for elem in scheme_elements:
                href = elem.get("href", "")
                text = elem.get_text(strip=True)
                
                # Filter for scheme-related links
                if text and len(text) > 5 and self._is_scheme_related(text, href):
                    scheme_name = self._clean_text(text)
                    
                    # Build full URL
                    if href.startswith("/"):
                        apply_link = f"https://www.india.gov.in{href}"
                    elif href.startswith("http"):
                        apply_link = href
                    else:
                        apply_link = f"https://www.india.gov.in/{href}"
                    
                    # Categorize based on keywords
                    category = self._categorize_scheme(scheme_name)
                    
                    schemes.append({
                        "scheme_name": scheme_name,
                        "apply_link": apply_link,
                        "source": "india.gov.in",
                        "category": category,
                    })
                    
            # Remove duplicates by name
            seen = set()
            unique_schemes = []
            for s in schemes:
                name_key = s["scheme_name"].lower().strip()
                if name_key not in seen:
                    seen.add(name_key)
                    unique_schemes.append(s)
            
            schemes = unique_schemes
            print(f"  ✓ Found {len(schemes)} schemes from india.gov.in")
            
        except Exception as e:
            print(f"  ⚠ Error scraping india.gov.in: {e}")
            self.failed_sources.append("india.gov.in")
        
        time.sleep(2)  # Respectful delay between requests
        return schemes

    def scrape_mygov(self) -> List[Dict]:
        """Scrape schemes from mygov.in"""
        schemes = []
        url = "https://www.mygov.in/shop/schemes/"
        
        print("\n🔍 Scraping mygov.in...")
        
        try:
            response = self._make_request(url)
            if not response:
                self.failed_sources.append("mygov.in")
                return schemes
                
            soup = BeautifulSoup(response.content, "html.parser")
            
            # mygov uses various structures - look for scheme listings
            # Common patterns: cards, list items, links
            scheme_elements = (
                soup.find_all("div", class_=re.compile(r"scheme|item|listing", re.I)) +
                soup.find_all("a", href=re.compile(r"scheme", re.I)) +
                soup.find_all("li", class_=re.compile(r"scheme", re.I))
            )
            
            for elem in scheme_elements[:50]:
                text = elem.get_text(strip=True)
                link = elem.find("a", href=True) or elem
                href = link.get("href", "") if hasattr(link, "get") else ""
                
                if text and len(text) > 10:
                    scheme_name = self._clean_text(text[:200])  # Limit length
                    
                    if self._is_potentially_scheme(text):
                        if href.startswith("/"):
                            apply_link = f"https://www.mygov.in{href}"
                        elif href.startswith("http"):
                            apply_link = href
                        else:
                            apply_link = url
                        
                        category = self._categorize_scheme(scheme_name)
                        
                        schemes.append({
                            "scheme_name": scheme_name,
                            "apply_link": apply_link,
                            "source": "mygov.in",
                            "category": category,
                        })
            
            # Remove duplicates
            seen = set()
            unique_schemes = []
            for s in schemes:
                name_key = s["scheme_name"].lower().strip()
                if name_key not in seen and len(name_key) > 5:
                    seen.add(name_key)
                    unique_schemes.append(s)
            
            schemes = unique_schemes
            print(f"  ✓ Found {len(schemes)} schemes from mygov.in")
            
        except Exception as e:
            print(f"  ⚠ Error scraping mygov.in: {e}")
            self.failed_sources.append("mygov.in")
        
        time.sleep(2)
        return schemes

    def scrape_data_gov(self) -> List[Dict]:
        """Scrape schemes/datasets from data.gov.in"""
        schemes = []
        # data.gov.in primarily has datasets, but also references government schemes
        urls_to_try = [
            "https://data.gov.in/sector",
            "https://data.gov.in/categories",
        ]
        
        print("\n🔍 Scraping data.gov.in...")
        
        try:
            for url in urls_to_try:
                response = self._make_request(url)
                if not response:
                    continue
                    
                soup = BeautifulSoup(response.content, "html.parser")
                
                # Look for sector/category links that might indicate schemes
                links = soup.find_all("a", href=True)
                
                for link in links[:30]:
                    href = link.get("href", "")
                    text = link.get_text(strip=True)
                    
                    # Only take relevant government scheme links
                    if text and len(text) > 5 and "government" in text.lower():
                        if href.startswith("/"):
                            apply_link = f"https://data.gov.in{href}"
                        elif href.startswith("http"):
                            apply_link = href
                        else:
                            apply_link = url
                        
                        category = self._categorize_scheme(text)
                        
                        schemes.append({
                            "scheme_name": self._clean_text(text),
                            "apply_link": apply_link,
                            "source": "data.gov.in",
                            "category": category,
                        })
                
                time.sleep(1)
            
            # Remove duplicates
            seen = set()
            unique_schemes = []
            for s in schemes:
                name_key = s["scheme_name"].lower().strip()
                if name_key not in seen and len(name_key) > 5:
                    seen.add(name_key)
                    unique_schemes.append(s)
            
            schemes = unique_schemes
            print(f"  ✓ Found {len(schemes)} items from data.gov.in")
            
        except Exception as e:
            print(f"  ⚠ Error scraping data.gov.in: {e}")
            self.failed_sources.append("data.gov.in")
        
        time.sleep(2)
        return schemes

    # ==================== HELPER METHODS ====================

    def _is_scheme_related(self, text: str, href: str) -> bool:
        """Check if text/link is scheme-related"""
        text_lower = text.lower()
        href_lower = href.lower()
        
        keywords = [
            "scheme", "yojana", "yojna", "scheme", "program", "mission",
            "fellowship", "scholarship", "grant", "subsidy", "benefit",
            "assistance", "support", "financial", "loan", "credit"
        ]
        
        return any(kw in text_lower or kw in href_lower for kw in keywords)

    def _is_potentially_scheme(self, text: str) -> bool:
        """Check if text might be a scheme name"""
        text_lower = text.lower()
        
        # Must contain some scheme-related keywords or be a reasonable length
        scheme_keywords = [
            "scheme", "yojana", "yojna", "program", "mission", "portal",
            "fellowship", "scholarship", "grant", "subsidy", "assistance",
            "support", "benefit", "loan", "credit", "pension", "insurance"
        ]
        
        return any(kw in text_lower for kw in scheme_keywords) or len(text) > 30

    def _categorize_scheme(self, name: str) -> str:
        """Categorize scheme based on keywords"""
        name_lower = name.lower()
        
        categories = {
            "agriculture": ["kisan", "farmer", "crop", "fasal", "krishi", "agriculture", "paddy", "wheat"],
            "education": ["scholarship", "education", "student", "vidya", "shiksha", "study", "college", "university"],
            "health": ["health", "medical", "hospital", "ayushman", "bima", "insurance", "treatment"],
            "housing": ["housing", "awaz", "home", "ghar", "building", " PMA "],
            "entrepreneurship": ["mudra", "startup", "entrepreneur", "business", "loan", "credit", "vendor"],
            "skill development": ["skill", "kaushal", "training", "employment", "job"],
            "pension": ["pension", "retirement", "vaya", "senior"],
            "rural": ["rural", "gram", "mgnrega", "nrega", "panchayat"],
            "women": ["woman", "women", "girl", "beti", "mahila"],
            "employment": ["employment", "job", "mgnrega", "wage", "nrega"],
            "welfare": ["welfare", "benefit", "assistance", "support"],
        }
        
        for category, keywords in categories.items():
            if any(kw in name_lower for kw in keywords):
                return category
        
        return "general"

    def _clean_text(self, text: str) -> str:
        """Clean extracted text"""
        # Remove extra whitespace and special characters
        text = re.sub(r'\s+', ' ', text)
        text = text.strip()
        # Remove non-ASCII characters that might cause issues
        text = text.encode('ascii', 'ignore').decode('ascii')
        return text[:200]  # Limit length

    # ==================== DATA NORMALIZATION ====================

    def normalize_scheme(self, scheme: Dict, next_id: int) -> Dict:
        """Normalize scraped scheme to match existing schema"""
        
        # Get base fields
        scheme_name = scheme.get("scheme_name", "Unknown Scheme")
        category = scheme.get("category", "general")
        apply_link = scheme.get("apply_link", "")
        
        # Check if this scheme already exists
        if scheme_name.lower().strip() in self.existing_names:
            return None  # Skip duplicates
        
        # Determine state (default to all for scraped schemes)
        state = scheme.get("state", "all")
        
        # Infer occupation based on category
        occupation = self._infer_occupation(category)
        
        # Create default values for required fields
        normalized = {
            "id": next_id,
            "scheme_name": scheme_name,
            "category": category,
            "min_age": scheme.get("min_age", 18),
            "max_age": scheme.get("max_age", 65),
            "income_limit": scheme.get("income_limit", 500000),
            "state": state,
            "occupation": occupation,
            "benefits": scheme.get("benefits", "Please visit the official website for complete details."),
            "description": scheme.get("description", f"Government scheme: {scheme_name}"),
            "required_documents": scheme.get("required_documents", ["Aadhaar Card", "Bank Account"]),
            "apply_link": apply_link,
            "tags": scheme.get("tags", self._generate_tags(scheme_name, category)),
            "scraped_at": datetime.now().isoformat(),
            "source": scheme.get("source", "scraped")
        }
        
        return normalized

    def _infer_occupation(self, category: str) -> List[str]:
        """Infer eligible occupations based on category"""
        occupation_map = {
            "agriculture": ["farmer"],
            "education": ["student"],
            "health": ["student", "farmer", "entrepreneur", "others"],
            "housing": ["student", "farmer", "entrepreneur", "others"],
            "entrepreneurship": ["entrepreneur", "farmer", "others"],
            "skill development": ["student", "farmer", "entrepreneur", "others"],
            "pension": ["farmer", "entrepreneur", "others"],
            "rural": ["farmer", "others"],
            "women": ["student", "farmer", "entrepreneur", "others"],
            "employment": ["farmer", "entrepreneur", "others"],
            "welfare": ["farmer", "entrepreneur", "others"],
            "general": ["student", "farmer", "entrepreneur", "others"],
        }
        return occupation_map.get(category, ["student", "farmer", "entrepreneur", "others"])

    def _generate_tags(self, name: str, category: str) -> List[str]:
        """Generate tags for a scheme"""
        tags = [category.lower()]
        
        # Add keywords as tags
        name_lower = name.lower()
        keywords = ["government", "central", "state", "scheme", "india"]
        
        for kw in keywords:
            if kw in name_lower:
                tags.append(kw)
        
        # Remove duplicates and limit
        return list(dict.fromkeys(tags))[:5]

    # ==================== MAIN RUN METHOD ====================

    def run(self) -> List[Dict]:
        """Run all scrapers and merge with existing data"""
        
        print("=" * 60)
        print("GOVERNMENT SCHEME SCRAPER")
        print("=" * 60)
        print(f"\nStarting scraping at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        all_scraped = []
        
        # Run all scrapers
        all_scraped.extend(self.scrape_india_gov())
        all_scraped.extend(self.scrape_mygov())
        all_scraped.extend(self.scrape_data_gov())
        
        print(f"\n📊 Total schemes collected from scraping: {len(all_scraped)}")
        
        # Normalize scraped schemes
        print("\n🔧 Normalizing scraped data...")
        
        # Get next available ID
        max_id = max((s.get("id", 0) for s in self.existing_schemes), default=0)
        
        normalized_schemes = []
        for i, scheme in enumerate(all_scraped, start=max_id + 1):
            normalized = self.normalize_scheme(scheme, i)
            if normalized:
                normalized_schemes.append(normalized)
                self.existing_names.add(normalized["scheme_name"].lower().strip())
        
        print(f"  ✓ Normalized {len(normalized_schemes)} new schemes (after deduplication)")
        
        # Merge with existing schemes
        merged_schemes = self.existing_schemes + normalized_schemes
        
        # Sort by ID
        merged_schemes.sort(key=lambda x: x.get("id", 0))
        
        # Save merged data
        self._save_schemes(merged_schemes)
        
        # Rebuild FAISS index
        print("\n🔄 Rebuilding FAISS embeddings...")
        self.rebuild_faiss_index()
        
        # Print summary
        print("\n" + "=" * 60)
        print("SCRAPING COMPLETE")
        print("=" * 60)
        print(f"Total schemes in dataset: {len(merged_schemes)}")
        print(f"New schemes added: {len(normalized_schemes)}")
        
        if self.failed_sources:
            print(f"Failed sources: {', '.join(self.failed_sources)}")
        
        print(f"\n✓ Dataset saved to: {self.schemes_file}")
        
        return merged_schemes

    def rebuild_faiss_index(self) -> bool:
        """Rebuild FAISS index for the RAG pipeline"""
        
        try:
            # Import required libraries
            import numpy as np
            
            try:
                import faiss
            except ImportError:
                print("  ⚠ FAISS not available, skipping index rebuild")
                return False
            
            try:
                from sentence_transformers import SentenceTransformer
            except ImportError:
                print("  ⚠ SentenceTransformers not available, skipping index rebuild")
                return False
            
            # Load schemes
            with open(self.schemes_file, "r", encoding="utf-8") as f:
                schemes = json.load(f)
            
            if not schemes:
                print("  ⚠ No schemes to index")
                return False
            
            # Create text representations
            def create_scheme_text(scheme):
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
            
            # Load model and create embeddings
            print("  Loading SentenceTransformer model...")
            model = SentenceTransformer('all-MiniLM-L6-v2')
            
            scheme_texts = [create_scheme_text(s) for s in schemes]
            print(f"  Encoding {len(scheme_texts)} schemes...")
            embeddings = model.encode(scheme_texts, show_progress_bar=False)
            
            # Normalize embeddings
            norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
            embeddings = embeddings / (norms + 1e-10)
            
            # Build FAISS index
            dimension = embeddings.shape[1]
            index = faiss.IndexFlatIP(dimension)
            index.add(embeddings.astype(np.float32))
            
            # Save index
            index_path = self.base_dir / "backend" / "faiss_index.bin"
            faiss.write_index(index, str(index_path))
            
            # Save embeddings for potential reuse
            embeddings_path = self.base_dir / "backend" / "embeddings.npy"
            np.save(str(embeddings_path), embeddings)
            
            print(f"  ✓ FAISS index rebuilt with {index.ntotal} vectors (dim={dimension})")
            print(f"    Index saved to: {index_path}")
            
            return True
            
        except ImportError as e:
            print(f"  ⚠ Required library not available: {e}")
            print("  Install with: pip install faiss-cpu sentence-transformers")
            return False
        except Exception as e:
            print(f"  ⚠ Error rebuilding FAISS index: {e}")
            return False


def main():
    """Main entry point for the scraper"""
    
    if not SCRAPING_AVAILABLE:
        print("ERROR: Scraping dependencies not installed.")
        print("Install with: pip install requests beautifulsoup4")
        return
    
    # Check if data directory exists
    base_dir = Path(__file__).parent.parent.absolute()
    data_dir = base_dir / "data"
    
    if not data_dir.exists():
        data_dir.mkdir(parents=True, exist_ok=True)
        print(f"Created data directory: {data_dir}")
    
    # Check if schemes.json exists
    schemes_file = data_dir / "schemes.json"
    if not schemes_file.exists():
        print(f"\n⚠ Warning: {schemes_file} does not exist.")
        print("  Creating empty schemes.json...")
        
        # Create empty array
        with open(schemes_file, "w", encoding="utf-8") as f:
            json.dump([], f)
    
    # Run scraper
    scraper = GovSchemeScraper()
    scraper.run()
    
    print("\n" + "=" * 60)
    print("NEXT STEPS:")
    print("=" * 60)
    print("1. Restart the FastAPI backend to use updated dataset")
    print("2. Run: cd backend && uvicorn main:app --reload")
    print("=" * 60)


if __name__ == "__main__":
    main()

