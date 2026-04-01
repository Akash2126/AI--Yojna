"""
Database module for the AI Government Scheme Platform.
Uses PostgreSQL when available, falls back to JSON file.
"""

import json
import os
from typing import List, Dict, Optional, Any
from contextlib import contextmanager

# Try to import PostgreSQL driver
try:
    import psycopg2
    from psycopg2.extras import RealDictCursor
    POSTGRES_AVAILABLE = True
except ImportError:
    POSTGRES_AVAILABLE = False

DATABASE_URL = os.getenv("DATABASE_URL", "")


class Database:
    """Database abstraction layer supporting PostgreSQL and JSON fallback"""

    def __init__(self):
        self.use_postgres = POSTGRES_AVAILABLE and bool(DATABASE_URL)
        self.connection = None

        if self.use_postgres:
            self._init_postgres()
        else:
            print("Using JSON file as database (PostgreSQL not configured)")
            self.schemes = self._load_json_data()

    def _init_postgres(self):
        """Initialize PostgreSQL connection and create tables"""
        try:
            self.connection = psycopg2.connect(DATABASE_URL)
            self._create_tables()
            self._seed_data()
            print("PostgreSQL connected successfully")
        except Exception as e:
            print(f"PostgreSQL connection failed: {e}. Falling back to JSON.")
            self.use_postgres = False
            self.schemes = self._load_json_data()

    def _create_tables(self):
        """Create database tables"""
        with self.connection.cursor() as cursor:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS schemes (
                    id SERIAL PRIMARY KEY,
                    scheme_name VARCHAR(255) NOT NULL,
                    category VARCHAR(100),
                    min_age INTEGER DEFAULT 0,
                    max_age INTEGER DEFAULT 120,
                    income_limit BIGINT DEFAULT 9999999,
                    state VARCHAR(100) DEFAULT 'all',
                    occupation JSONB DEFAULT '[]',
                    benefits TEXT,
                    description TEXT,
                    required_documents JSONB DEFAULT '[]',
                    apply_link VARCHAR(500),
                    tags JSONB DEFAULT '[]',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS user_queries (
                    id SERIAL PRIMARY KEY,
                    user_profile JSONB,
                    eligible_count INTEGER,
                    query_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)

            self.connection.commit()

    def _seed_data(self):
        """Seed database with initial scheme data"""
        with self.connection.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) FROM schemes")
            count = cursor.fetchone()[0]

            if count == 0:
                schemes = self._load_json_data()
                for scheme in schemes:
                    cursor.execute("""
                        INSERT INTO schemes 
                        (scheme_name, category, min_age, max_age, income_limit, state, 
                         occupation, benefits, description, required_documents, apply_link, tags)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """, (
                        scheme["scheme_name"], scheme["category"],
                        scheme["min_age"], scheme["max_age"], scheme["income_limit"],
                        scheme["state"], json.dumps(scheme["occupation"]),
                        scheme["benefits"], scheme.get("description", ""),
                        json.dumps(scheme["required_documents"]),
                        scheme["apply_link"], json.dumps(scheme.get("tags", []))
                    ))
                self.connection.commit()
                print(f"Seeded {len(schemes)} schemes into PostgreSQL")

    def _load_json_data(self) -> List[Dict]:
        """Load scheme data from JSON file"""
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        data_path = os.path.join(base_dir, "data", "schemes.json")

        try:
            with open(data_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except FileNotFoundError:
            print(f"schemes.json not found at {data_path}")
            return []

    def get_all_schemes(self) -> List[Dict]:
        """Retrieve all schemes from database"""
        if self.use_postgres and self.connection:
            try:
                with self.connection.cursor(cursor_factory=RealDictCursor) as cursor:
                    cursor.execute("SELECT * FROM schemes ORDER BY id")
                    return [dict(row) for row in cursor.fetchall()]
            except Exception as e:
                print(f"Database query error: {e}")

        return self.schemes

    def get_scheme_by_id(self, scheme_id: int) -> Optional[Dict]:
        """Get a specific scheme by ID"""
        if self.use_postgres and self.connection:
            try:
                with self.connection.cursor(cursor_factory=RealDictCursor) as cursor:
                    cursor.execute("SELECT * FROM schemes WHERE id = %s", (scheme_id,))
                    row = cursor.fetchone()
                    return dict(row) if row else None
            except Exception as e:
                print(f"Database query error: {e}")

        return next((s for s in self.schemes if s.get("id") == scheme_id), None)

    def log_query(self, user_profile: Dict, eligible_count: int):
        """Log user query for analytics (only with PostgreSQL)"""
        if self.use_postgres and self.connection:
            try:
                with self.connection.cursor() as cursor:
                    cursor.execute("""
                        INSERT INTO user_queries (user_profile, eligible_count)
                        VALUES (%s, %s)
                    """, (json.dumps(user_profile), eligible_count))
                    self.connection.commit()
            except Exception as e:
                print(f"Failed to log query: {e}")

    def close(self):
        """Close database connection"""
        if self.connection:
            self.connection.close()


# Singleton instance
db = Database()
