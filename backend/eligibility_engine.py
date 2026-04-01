import json
import os
from typing import List, Dict, Optional, Any


class EligibilityEngine:
    """
    Rule-based eligibility engine that checks user profiles against scheme criteria.
    Uses structured data to avoid hallucination.
    """

    def __init__(self):
        self.schemes = self._load_schemes()

    def _load_schemes(self) -> List[Dict]:
        """Load schemes from JSON file"""
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        data_path = os.path.join(base_dir, "data", "schemes.json")

        try:
            with open(data_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except FileNotFoundError:
            print(f"Warning: schemes.json not found at {data_path}. Using empty list.")
            return []

    def get_all_schemes(self) -> List[Dict]:
        return self.schemes

    def get_scheme_by_id(self, scheme_id: int) -> Optional[Dict]:
        for scheme in self.schemes:
            if scheme.get("id") == scheme_id:
                return scheme
        return None

    def check_eligibility(
        self,
        age: int,
        income: float,
        state: str,
        occupation: str,
        category: Optional[str] = None,
        gender: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Check eligibility for all schemes based on user profile.
        Returns eligible schemes with reasons.
        """
        eligible_schemes = []
        ineligible_schemes = []

        for scheme in self.schemes:
            is_eligible, reasons, failed_reasons = self._check_single_scheme(
                scheme=scheme,
                age=age,
                income=income,
                state=state,
                occupation=occupation,
                category=category,
                gender=gender
            )

            scheme_copy = scheme.copy()

            if is_eligible:
                scheme_copy["eligible"] = True
                scheme_copy["eligibility_reasons"] = reasons
                scheme_copy["why_you_qualify"] = reasons  # New field for explainability
                scheme_copy["match_score"] = self._calculate_match_score(scheme, age, income, occupation)
                eligible_schemes.append(scheme_copy)
            else:
                scheme_copy["eligible"] = False
                scheme_copy["failed_reasons"] = failed_reasons
                ineligible_schemes.append(scheme_copy)

        # Sort eligible schemes by match score
        eligible_schemes.sort(key=lambda x: x.get("match_score", 0), reverse=True)

        return {
            "eligible_schemes": eligible_schemes,
            "ineligible_schemes": ineligible_schemes,
            "total_checked": len(self.schemes),
            "total_eligible": len(eligible_schemes)
        }

    def _check_single_scheme(
        self,
        scheme: Dict,
        age: int,
        income: float,
        state: str,
        occupation: str,
        category: Optional[str] = None,
        gender: Optional[str] = None
    ) -> tuple[bool, List[str], List[str]]:
        """
        Check eligibility for a single scheme.
        Returns (is_eligible, passed_reasons, failed_reasons)
        """
        passed = []
        failed = []

        # Age check
        min_age = scheme.get("min_age", 0)
        max_age = scheme.get("max_age", 120)
        if min_age <= age <= max_age:
            passed.append(f"Age {age} is within eligible range ({min_age}–{max_age} years)")
        else:
            failed.append(f"Age {age} is outside eligible range ({min_age}–{max_age} years)")

        # Income check
        income_limit = scheme.get("income_limit", float('inf'))
        if income <= income_limit:
            passed.append(f"Annual income ₹{income:,.0f} is within the limit of ₹{income_limit:,.0f}")
        else:
            failed.append(f"Annual income ₹{income:,.0f} exceeds the limit of ₹{income_limit:,.0f}")

        # State check
        scheme_state = scheme.get("state", "all").lower()
        user_state = state.lower()
        if scheme_state == "all" or scheme_state == user_state:
            if scheme_state == "all":
                passed.append("Scheme is available in all states")
            else:
                passed.append(f"Scheme is available in {state}")
        else:
            failed.append(f"Scheme is only available in {scheme.get('state')}, not in {state}")

        # Occupation check
        scheme_occupations = [o.lower() for o in scheme.get("occupation", [])]
        user_occupation = occupation.lower()
        if not scheme_occupations or user_occupation in scheme_occupations or "all" in scheme_occupations:
            passed.append(f"Occupation '{occupation}' matches scheme requirements")
        else:
            failed.append(f"Occupation '{occupation}' does not match required: {', '.join(scheme_occupations)}")

        is_eligible = len(failed) == 0
        return is_eligible, passed, failed

    def _calculate_match_score(self, scheme: Dict, age: int, income: float, occupation: str) -> float:
        """Calculate a relevance/match score for sorting"""
        score = 100.0

        # Higher score for occupation match
        scheme_occupations = [o.lower() for o in scheme.get("occupation", [])]
        if occupation.lower() in scheme_occupations:
            score += 20

        # Higher score for income closer to limit (more targeted)
        income_limit = scheme.get("income_limit", float('inf'))
        if income_limit != float('inf') and income_limit > 0:
            ratio = income / income_limit
            score += (1 - ratio) * 10  # Higher score for lower income ratio

        # State-specific schemes get slight boost (more targeted)
        if scheme.get("state", "all").lower() != "all":
            score += 5

        return round(score, 2)

    def get_schemes_by_category(self, category: str) -> List[Dict]:
        """Get schemes filtered by category"""
        return [s for s in self.schemes if s.get("category", "").lower() == category.lower()]

    def get_schemes_by_state(self, state: str) -> List[Dict]:
        """Get schemes for a specific state (including national schemes)"""
        state_lower = state.lower()
        return [
            s for s in self.schemes
            if s.get("state", "all").lower() == "all"
            or s.get("state", "").lower() == state_lower
        ]
