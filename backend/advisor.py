"""
Advisor Engine - AI-powered scheme recommendations using GenAI.
Coordinates between RAG pipeline, eligibility engine, and Gemini for intelligent recommendations.
Supports AI Tool Calling (Agent Mode) for automatic function selection.
"""

from typing import List, Dict, Optional, Any
import json
import re

from .genai_service import genai_service
from .eligibility_engine import EligibilityEngine
from .rag_pipeline import RAGPipeline
import logging
import traceback

logger = logging.getLogger(__name__)


# ==================== Helper Functions ====================

def clean_scheme_name(scheme_name: str) -> str:
    """
    Clean scheme name by removing unwanted prefixes like 'Loading...'.
    
    Args:
        scheme_name: The raw scheme name
        
    Returns:
        Cleaned scheme name
    """
    if not scheme_name:
        return ""
    
    # Remove "Loading..." prefix (at the start)
    cleaned = re.sub(r'^Loading\.\.\.?', '', scheme_name, flags=re.IGNORECASE).strip()
    
    # Also remove "Government scheme: Loading..." pattern (in the middle)
    cleaned = re.sub(r'^Government scheme:\s*Loading\.\.\.?\s*', '', cleaned, flags=re.IGNORECASE).strip()
    
    # Also remove "Government scheme:" prefix entirely
    cleaned = re.sub(r'^Government scheme:\s*', '', cleaned, flags=re.IGNORECASE).strip()
    
    # Also clean any other common prefixes
    cleaned = re.sub(r'^[|\-\s]*', '', cleaned).strip()
    
    return cleaned if cleaned else scheme_name


def clean_tool_result(tool_name: str, tool_result: Any) -> Any:
    """
    Clean tool results by removing 'Loading...' prefixes from scheme names.
    
    Args:
        tool_name: Name of the tool that was executed
        tool_result: The raw result from tool execution
        
    Returns:
        Cleaned tool result
    """
    if tool_result is None:
        return tool_result
    
    # Handle dictionary results (e.g., from check_eligibility, generate_application_guide)
    if isinstance(tool_result, dict):
        result_copy = tool_result.copy()
        
        # Check for eligible_schemes
        if "eligible_schemes" in result_copy and isinstance(result_copy["eligible_schemes"], list):
            result_copy["eligible_schemes"] = [
                clean_scheme_dict(s) for s in result_copy["eligible_schemes"]
            ]
        
        # Check for results
        if "results" in result_copy and isinstance(result_copy["results"], list):
            result_copy["results"] = [
                clean_scheme_dict(s) for s in result_copy["results"]
            ]
        
        # Clean scheme_name if present
        if "scheme_name" in result_copy and isinstance(result_copy["scheme_name"], str):
            result_copy["scheme_name"] = clean_scheme_name(result_copy["scheme_name"])
        
        return result_copy
    
    # Handle list results (e.g., from search_schemes)
    if isinstance(tool_result, list):
        return [clean_scheme_dict(item) if isinstance(item, dict) else item for item in tool_result]
    
    return tool_result


def clean_scheme_dict(scheme: Dict) -> Dict:
    """
    Clean a scheme dictionary by removing 'Loading...' from scheme_name and description.
    
    Args:
        scheme: Scheme dictionary
        
    Returns:
        Cleaned scheme dictionary
    """
    if not isinstance(scheme, dict):
        return scheme
    
    scheme_copy = scheme.copy()
    
    # Clean scheme_name if present
    if "scheme_name" in scheme_copy and isinstance(scheme_copy["scheme_name"], str):
        scheme_copy["scheme_name"] = clean_scheme_name(scheme_copy["scheme_name"])
    
    # Clean description if present (remove "Loading..." and other bad text)
    if "description" in scheme_copy and isinstance(scheme_copy["description"], str):
        scheme_copy["description"] = clean_scheme_name(scheme_copy["description"])
    
    return scheme_copy


# Tool function mappings
class ToolFunctions:
    """Container for tool functions that can be executed"""
    
    def __init__(self):
        self.eligibility_engine = EligibilityEngine()
        self.rag_pipeline = RAGPipeline()
    
    def check_eligibility(
        self,
        age: int,
        income: float,
        state: str,
        occupation: str,
        category: Optional[str] = None,
        gender: Optional[str] = None
    ) -> Dict[str, Any]:
        """Check eligibility for all schemes based on user profile"""
        return self.eligibility_engine.check_eligibility(
            age=age,
            income=income,
            state=state,
            occupation=occupation,
            category=category,
            gender=gender
        )
    
    def search_schemes(
        self,
        query: str,
        user_profile: Optional[Dict] = None,
        top_k: int = 5
    ) -> List[Dict]:
        """Search for relevant schemes using RAG pipeline"""
        return self.rag_pipeline.search(
            query=query,
            user_profile=user_profile,
            top_k=top_k
        )
    
    def generate_application_guide(
        self,
        scheme_name: str,
        profile: Dict
    ) -> Dict:
        """Generate step-by-step application guide for a specific scheme"""
        # Import here to avoid circular imports
        from .advisor import AdvisorEngine
        advisor = AdvisorEngine()
        return advisor.generate_application_guide_sync(scheme_name, profile)


# Global tool functions instance
tool_functions = ToolFunctions()


# In-memory conversation store: {session_id: [{"role": "user"|"assistant", "content": "..."}]}
conversation_memory: Dict[str, List[Dict[str, str]]] = {}

# Maximum number of messages to keep in memory (5 user + 5 assistant = 10)
MAX_MEMORY_SIZE = 10


def get_conversation_history(session_id: str) -> List[Dict[str, str]]:
    """Retrieve conversation history for a given session."""
    return conversation_memory.get(session_id, [])


def add_to_memory(session_id: str, role: str, content: str):
    """Add a message to the conversation memory."""
    if session_id not in conversation_memory:
        conversation_memory[session_id] = []
    
    conversation_memory[session_id].append({"role": role, "content": content})
    
    # Keep only the last MAX_MEMORY_SIZE messages
    if len(conversation_memory[session_id]) > MAX_MEMORY_SIZE:
        conversation_memory[session_id] = conversation_memory[session_id][-MAX_MEMORY_SIZE:]


def clear_session_memory(session_id: str):
    """Clear memory for a specific session."""
    if session_id in conversation_memory:
        del conversation_memory[session_id]


def build_conversation_context(session_id: str) -> str:
    """Build conversation history context for the prompt."""
    history = get_conversation_history(session_id)
    if not history:
        return ""
    
    context_parts = []
    for msg in history:
        role_label = "User" if msg["role"] == "user" else "Assistant"
        context_parts.append(f"{role_label}: {msg['content']}")
    
    return "\n".join(context_parts)


# ==================== Tool Execution Functions ====================

def execute_tool(tool_name: str, tool_input: str, profile: Dict) -> Any:
    """
    Execute the selected tool with the given input.
    
    Args:
        tool_name: Name of the tool to execute
        tool_input: Input string from AI tool selection
        profile: User profile for context
        
    Returns:
        Tool execution result (varies by tool) - cleaned of "Loading..." prefixes
    """
    
    if tool_name == "check_eligibility":
        # Parse eligibility parameters from tool_input or profile
        age = profile.get("age", 0)
        income = profile.get("income", 0)
        state = profile.get("state", "")
        occupation = profile.get("occupation", "")
        category = profile.get("category")
        gender = profile.get("gender")
        
        # Try to extract from tool_input if provided
        input_lower = tool_input.lower()
        if "age" in input_lower:
            age_match = re.search(r'(\d+)', tool_input)
            if age_match:
                age = int(age_match.group(1))
        
        result = tool_functions.check_eligibility(
            age=age,
            income=income,
            state=state,
            occupation=occupation,
            category=category,
            gender=gender
        )
        # Clean the result before returning
        return clean_tool_result(tool_name, result)
    
    elif tool_name == "search_schemes":
        # Use tool_input as the search query
        query = tool_input if tool_input else profile.get("occupation", "government schemes")
        
        result = tool_functions.search_schemes(
            query=query,
            user_profile=profile,
            top_k=5
        )
        # Clean the result before returning
        return clean_tool_result(tool_name, result)
    
    elif tool_name == "generate_application_guide":
        # Use tool_input as the scheme name
        scheme_name = tool_input
        
        result = tool_functions.generate_application_guide(
            scheme_name=scheme_name,
            profile=profile
        )
        # Clean the result before returning
        return clean_tool_result(tool_name, result)
    
    else:
        return {"error": f"Unknown tool: {tool_name}"}


# ==================== Advisor Engine Class ====================

class AdvisorEngine:
    """
    AI-powered advisor using Google Gemini API.
    Generates explanations and recommendations based on eligibility results.
    Falls back to rule-based explanations if API is unavailable.
    
    Supports Agent Mode with AI Tool Calling for automatic function selection.
    """

    def __init__(self):
        self.genai_service = genai_service
        self.eligibility_engine = EligibilityEngine()
        self.rag_pipeline = RAGPipeline()
        self.use_agent_mode = True  # Enable Agent Mode by default

    async def generate_explanation(
        self,
        profile: Dict,
        eligible_schemes: List[Dict]
    ) -> str:
        """Generate explanation with safety wrapper"""
        try:
            return await self.genai_service.generate_explanation(
                profile=profile,
                eligible_schemes=eligible_schemes
            )
        except Exception as e:
            tb = traceback.format_exc()
            logger.error(f"❌ Advisor explanation failed: {e}\n{tb}")
            # Safe fallback
            count = len(eligible_schemes)
            return (
                f"Found {count} matching schemes for your profile. "
                f"Click links to apply. AI temporarily unavailable."
            )

    async def generate_recommendations(
        self,
        profile: Dict,
        query: str,
        relevant_schemes: List[Dict]
    ) -> str:
        """Generate recommendations with safety"""
        try:
            return await self.genai_service.generate_recommendations(
                profile=profile,
                query=query,
                relevant_schemes=relevant_schemes
            )
        except Exception as e:
            logger.error(f"❌ Advisor recommendations failed: {e}")
            return f"Found {len(relevant_schemes)} schemes. Check details above to apply."

    async def generate_advisor_response(
        self,
        profile: Dict,
        query: str,
        schemes: List[Dict]
    ) -> Dict:
        """Safe advisor response with fallback"""
        try:
            return await self.genai_service.generate_advisor_response(
                profile=profile,
                query=query,
                schemes=schemes
            )
        except Exception as e:
            logger.error(f"❌ Advisor response failed: {e}\n{traceback.format_exc()}")
            return {
                "explanation": f"Found {len(schemes)} matching schemes for your query.",
                "benefits": "Check scheme cards above for benefits.",
                "application_guidance": "Visit official portals via scheme links to apply."
            }

    async def handle_agent_query(
        self,
        query: str,
        profile: Dict,
        session_id: Optional[str] = None
    ) -> Dict:
        """
        Handle user query using Agent Mode (AI Tool Calling).
        The AI automatically decides which tool to use, executes it, and generates a final response.
        
        Args:
            query: User's question or request
            profile: User profile information
            session_id: Optional session ID for conversation memory
            
        Returns:
            Dict with response, tool_used, and execution_result
        """
        # Ensure query and profile are not None
        if query is None:
            query = ""
        if profile is None:
            profile = {}
        
        # Add user message to memory if session_id is provided
        if session_id:
            add_to_memory(session_id, "user", query)
        
        # Build conversation context
        conversation_context = ""
        if session_id:
            conversation_context = build_conversation_context(session_id)
        
        # Ensure Gemini is initialized
        self.genai_service._ensure_initialized()
        
        # Step 1: Select appropriate tool
        tool_selection = await self.genai_service.select_tool(query, profile)
        
        if not tool_selection:
            # Fallback: use search_schemes as default
            tool_selection = {"tool": "search_schemes", "input": query}
        
        tool_name = tool_selection.get("tool", "search_schemes")
        tool_input = tool_selection.get("input", query)
        
        # Step 2: Execute the selected tool
        try:
            tool_result = execute_tool(tool_name, tool_input, profile)
        except Exception as e:
            print(f"Tool execution error: {e}")
            tool_result = {"error": str(e)}
        
        # Step 3: Generate final response using Gemini
        if self.genai_service.model:
            final_response = await self.genai_service.generate_final_response(
                user_query=query,
                profile=profile,
                tool_name=tool_name,
                tool_input=tool_input,
                tool_result=tool_result,
                conversation_context=conversation_context
            )
        else:
            # Use fallback response
            final_response = self._generate_agent_fallback(query, profile, tool_name, tool_result)
        
        # Add assistant response to memory if session_id is provided
        if session_id and final_response.get("response"):
            add_to_memory(session_id, "assistant", final_response.get("response", ""))
        
        return {
            "response": final_response.get("response", ""),
            "tool_used": tool_name,
            "tool_input": tool_input,
            "execution_result": tool_result,
            "schemes": final_response.get("schemes", []),
            "next_steps": final_response.get("next_steps", "")
        }

    def _generate_agent_fallback(
        self,
        query: str,
        profile: Dict,
        tool_name: str,
        tool_result: Any
    ) -> Dict:
        """Generate fallback response when AI is unavailable"""
        
        if tool_name == "check_eligibility":
            if isinstance(tool_result, dict) and "eligible_schemes" in tool_result:
                schemes = tool_result["eligible_schemes"]
                scheme_names = [s.get("scheme_name") for s in schemes[:3]]
                return {
                    "response": f"Based on your profile, you are eligible for {len(schemes)} schemes including {', '.join(scheme_names)}. Visit the official portals to apply.",
                    "schemes": scheme_names,
                    "next_steps": "Gather required documents and apply through official scheme portals."
                }
        
        elif tool_name == "search_schemes":
            if isinstance(tool_result, list):
                scheme_names = [s.get("scheme_name") for s in tool_result[:3]]
                return {
                    "response": f"Found {len(tool_result)} schemes matching your search. Key options include {', '.join(scheme_names)}.",
                    "schemes": scheme_names,
                    "next_steps": "Review each scheme's eligibility and apply through official portals."
                }
        
        elif tool_name == "generate_application_guide":
            if isinstance(tool_result, dict) and "steps_to_apply" in tool_result:
                return {
                    "response": f"Application guide generated. Follow the steps provided to apply.",
                    "schemes": [tool_result.get("scheme_name", "")],
                    "next_steps": " ".join(tool_result.get("steps_to_apply", []))
                }
        
        return {
            "response": "I've retrieved the information you requested. Please check the results above.",
            "schemes": [],
            "next_steps": "Visit official government portals for more details."
        }

    async def stream_advisor_response(
        self,
        profile: Dict,
        query: str,
        schemes: List[Dict],
        session_id: str = None,
        use_agent_mode: bool = None
    ):
        """
        Stream advisor response token by token.
        Supports both Agent Mode (tool calling) and traditional streaming.
        
        Args:
            profile: User profile information
            query: User's question
            schemes: Pre-fetched schemes (used in traditional mode)
            session_id: Optional session ID for conversation memory
            use_agent_mode: Override for agent mode (default: use self.use_agent_mode)
        """
        # Determine whether to use agent mode
        if use_agent_mode is None:
            use_agent_mode = self.use_agent_mode
        
        # Use Agent Mode if enabled
        if use_agent_mode and self.genai_service.has_api:
            async for chunk in self._stream_agent_response(profile, query, session_id):
                yield chunk
            return
        
        # Fallback to traditional streaming
        async for chunk in self._stream_traditional_response(profile, query, schemes, session_id):
            yield chunk

    async def _stream_agent_response(
        self,
        profile: Dict,
        query: str,
        session_id: Optional[str]
    ):
        """
        Stream response using Agent Mode (tool calling).
        
        Flow:
        1. AI selects appropriate tool based on user query
        2. Tool executes and captures result in tool_result
        3. Tool result is sent to Gemini for natural language explanation
        4. Gemini's explanation is yielded to frontend (no raw tool output)
        """
        # Ensure query is never None
        if query is None:
            query = ""
        
        # Ensure profile is never None
        if profile is None:
            profile = {}
        
        # Add user message to memory
        if session_id:
            add_to_memory(session_id, "user", query)

        # Build conversation context
        conversation_context = ""
        if session_id:
            conversation_context = build_conversation_context(session_id)
        
        # Ensure Gemini is initialized
        self.genai_service._ensure_initialized()
        
        # Step 1: Select appropriate tool
        tool_selection = await self.genai_service.select_tool(query, profile)
        
        if not tool_selection:
            tool_selection = {"tool": "search_schemes", "input": query}
        
        tool_name = tool_selection.get("tool", "search_schemes")
        tool_input = tool_selection.get("input", query)
        
        # Step 2: Execute the selected tool and capture result
        try:
            tool_result = execute_tool(tool_name, tool_input, profile)
        except Exception as e:
            print(f"Tool execution error: {e}")
            tool_result = {"error": str(e)}
        
        # Step 3: Generate final response using Gemini (natural language explanation)
        # The tool result is sent to Gemini which generates a clean, user-friendly explanation
        # No raw tool output is sent to frontend - only Gemini's explanation
        if self.genai_service.model:
            full_response = ""
            async for chunk in self.genai_service.stream_generate_content(
                self.genai_service.build_final_response_prompt(
                    query, profile, tool_name, tool_input, tool_result, conversation_context
                ),
                max_tokens=600
            ):
                full_response += chunk
                yield chunk
            
            # Add to memory
            if session_id and full_response:
                add_to_memory(session_id, "assistant", full_response)
        else:
            # Use fallback
            fallback = self._generate_agent_fallback(query, profile, tool_name, tool_result)
            yield fallback.get("response", "")
            if session_id:
                add_to_memory(session_id, "assistant", fallback.get("response", ""))

    async def _stream_traditional_response(
        self,
        profile: Dict,
        query: str,
        schemes: List[Dict],
        session_id: Optional[str]
    ):
        """
        Stream response using traditional method (pre-fetched schemes).
        """
        # Ensure query is never None
        if query is None:
            query = ""
        
        # Ensure profile is never None
        if profile is None:
            profile = {}
        
        # Ensure schemes is never None
        if schemes is None:
            schemes = []

        # Clean scheme names to remove "Loading..." prefixes
        schemes = [clean_scheme_dict(s) if isinstance(s, dict) else s for s in schemes]

        # Add user message to memory if session_id is provided
        if session_id:
            add_to_memory(session_id, "user", query)

        # Build conversation context from memory
        conversation_context = ""
        if session_id:
            conversation_context = build_conversation_context(session_id)
        
        # Ensure Gemini is initialized
        self.genai_service._ensure_initialized()
        
        if not schemes:
            yield "No matching schemes found for your profile. Try exploring different criteria or checking state-specific schemes."
            return

        schemes_info = "\n".join([
            f"- {s.get('scheme_name')}: Benefits: {s.get('benefits', 'N/A')[:150]}"
            for s in schemes[:5]
        ])

        # Build prompt with conversation history if available
        conversation_section = ""
        if conversation_context:
            conversation_section = f"""
Conversation so far:
{conversation_context}
"""

        # IMPROVED PROMPT: Clean structured response format
        prompt = f"""You are an AI Government Scheme Advisor.

User Question:
{query}

Relevant schemes retrieved from the database:
{schemes_info}

Instructions:

* Explain the schemes clearly in a conversational way.
* Do NOT list scheme names separately as bullet points at the end.
* Do NOT repeat "Relevant schemes:" or "Key options include:" phrases.
* Do NOT show raw database text.
* Remove words like "Loading..." or incomplete titles.
* Make the response clear and helpful for users.
* Provide a friendly, concise answer that integrates scheme information naturally.

Your response should be in a conversational paragraph format, not a list.

End with a helpful suggestion about applying through official portals.

Now generate your response:"""

        # Stream from Gemini model
        full_response = ""
        if self.genai_service.model:
            async for chunk in self.genai_service.stream_generate_content(prompt, max_tokens=600):
                full_response += chunk
                yield chunk
        else:
            # Fallback to rule-based response (non-streaming)
            fallback = self._generate_advisor_fallback(profile, schemes)
            full_response = f"{fallback.get('explanation', '')}\n\n**Benefits:**\n{fallback.get('benefits', '')}\n\n**Application Guidance:**\n{fallback.get('application_guidance', '')}"
            yield full_response

        # Add assistant response to memory if session_id is provided
        if session_id and full_response:
            add_to_memory(session_id, "assistant", full_response)

    def _generate_advisor_fallback(self, profile: Dict, schemes: List[Dict]) -> Dict:
        """Generate fallback advisor response without AI"""
        name = profile.get('name', 'You')
        occupation = profile.get('occupation', 'citizen')
        state = profile.get('state', 'your state')
        
        explanation = f"Based on your profile as a {occupation} from {state}, "
        
        if len(schemes) == 1:
            explanation += f"the {schemes[0].get('scheme_name')} appears to be a good match for you."
        elif len(schemes) > 1:
            scheme_names = ", ".join([s.get('scheme_name') for s in schemes[:3]])
            explanation += f"you may qualify for several schemes including {scheme_names}."
        else:
            explanation += "no specific schemes matched your criteria. Try exploring different options."
        
        benefits = []
        for scheme in schemes[:3]:
            ben = scheme.get("benefits", "Benefits not specified")
            benefits.append(f"- {scheme.get('scheme_name')}: {ben[:100]}")
        
        application_guidance = (
            "To apply: 1) Gather required documents (Aadhaar, income certificate, bank account). "
            "2) Visit the official scheme portal. "
            "3) Fill the application form and submit. "
            "4) Keep track of your application status using the reference number."
        )
        
        return {
            "explanation": explanation,
            "benefits": "\n".join(benefits) if benefits else "No benefits information available.",
            "application_guidance": application_guidance
        }

    async def generate_next_steps(
        self,
        profile: Dict,
        top_scheme: Dict
    ) -> str:
        """Generate step-by-step application guidance for a specific scheme"""
        
        # Safely get profile values with defaults
        age = profile.get('age', 0) if profile else 0
        occupation = profile.get('occupation', 'citizen') if profile else 'citizen'
        state = profile.get('state', 'your area') if profile else 'your area'
        
        prompt = f"""A {age}-year-old {occupation} from {state} 
wants to apply for "{top_scheme.get('scheme_name', 'this scheme')}".

Required documents: {', '.join(top_scheme.get('required_documents', []))}
Apply at: {top_scheme.get('apply_link')}

Give 3 clear, numbered steps to apply. Be concise and practical."""

        # Try Gemini model
        if self.genai_service.model:
            result = await self.genai_service._call_gemini_model(prompt, max_tokens=300)
            if result:
                return result

        # Fallback
        docs = ", ".join(top_scheme.get("required_documents", ["Aadhaar Card", "Bank Account"])[:3])
        return (f"1. Gather required documents: {docs}.\n"
                f"2. Visit the official portal: {top_scheme.get('apply_link')}\n"
                f"3. Fill the online application form and upload documents. Keep your application reference number safe.")

    async def generate_application_guide(
        self,
        scheme_name: str,
        profile: Dict
    ) -> Dict:
        """
        Generate a step-by-step application guide for a specific scheme.
        Returns structured JSON with why_you_qualify, benefits, steps_to_apply, and required_documents.
        """
        # Ensure Gemini is initialized
        self.genai_service._ensure_initialized()
        
        # Safely get profile values with defaults
        age = profile.get('age', 0) if profile else 0
        income = profile.get('income', 0) if profile else 0
        occupation = profile.get('occupation', 'citizen') if profile else 'citizen'
        state = profile.get('state', 'your area') if profile else 'your area'
        category = profile.get('category', 'General') if profile else 'General'
        
        prompt = f"""You are a helpful Indian government scheme advisor.

User Profile:
- Age: {age} years
- Annual Income: ₹{income:,.0f}
- State: {state}
- Occupation: {occupation}
- Category: {category}

Scheme: {scheme_name}

Generate a simple step-by-step guide in JSON format explaining:
1. Why the user qualifies for this scheme (based on their profile)
2. What benefits the scheme provides
3. Step-by-step instructions on how to apply (4-5 clear steps)
4. Required documents needed for application

Return the response as a JSON object with this exact structure:
{{
  "why_you_qualify": "Explanation of why the user qualifies based on their profile",
  "benefits": "Key benefits of the scheme",
  "steps_to_apply": ["Step 1: ...", "Step 2: ...", "Step 3: ...", "Step 4: ...", "Step 5: ..."],
  "required_documents": ["Document 1", "Document 2", "Document 3"]
}}

Keep the explanation clear and beginner-friendly. Be specific to the user's profile details provided above."""

        # Try Gemini model
        response = None
        if self.genai_service.model:
            response = await self.genai_service._call_gemini_model(prompt, max_tokens=800)
        
        if response:
            return self._parse_application_guide(response, profile, scheme_name)
        
        return self._generate_application_guide_fallback(scheme_name, profile)

    # Synchronous version for tool functions
    def generate_application_guide_sync(
        self,
        scheme_name: str,
        profile: Dict
    ) -> Dict:
        """Synchronous version of generate_application_guide for tool functions"""
        import asyncio
        
        # Safely get profile values with defaults
        age = profile.get('age', 0) if profile else 0
        income = profile.get('income', 0) if profile else 0
        occupation = profile.get('occupation', 'citizen') if profile else 'citizen'
        state = profile.get('state', 'your area') if profile else 'your area'
        category = profile.get('category', 'General') if profile else 'General'
        
        # Find scheme in database
        scheme = None
        for s in self.eligibility_engine.schemes:
            if s.get('scheme_name', '').lower() == scheme_name.lower():
                scheme = s
                break
        
        if not scheme:
            # Try partial match
            for s in self.eligibility_engine.schemes:
                if scheme_name.lower() in s.get('scheme_name', '').lower():
                    scheme = s
                    break
        
        if scheme:
            return {
                "scheme_name": scheme.get('scheme_name', scheme_name),
                "why_you_qualify": f"Based on your profile as a {occupation} aged {age} from {state} with annual income of ₹{income:,.0f}, you should check the official eligibility criteria for {scheme.get('scheme_name')}.",
                "benefits": scheme.get('benefits', 'Please visit the official government portal to get accurate benefits information.'),
                "steps_to_apply": [
                    f"1. Visit the official portal: {scheme.get('apply_link', 'N/A')}",
                    "2. Check eligibility criteria for this scheme",
                    "3. Gather required documents",
                    "4. Fill the application form online",
                    "5. Submit and note your application reference number"
                ],
                "required_documents": scheme.get('required_documents', ['Aadhaar Card', 'Bank Account Details', 'Income Certificate'])
            }
        
        return self._generate_application_guide_fallback(scheme_name, profile)

    def _parse_application_guide(self, response: str, profile: Dict, scheme_name: str) -> Dict:
        """Parse Gemini response for application guide"""
        import json
        import re
        
        # Try to extract JSON from response
        try:
            # Look for JSON block
            json_match = re.search(r'\[[\s\S]*\]|\{[\s\S]*\}', response)
            if json_match:
                parsed = json.loads(json_match.group())
                # Handle if it's wrapped in array or object
                if isinstance(parsed, dict):
                    return {
                        "why_you_qualify": parsed.get("why_you_qualify", ""),
                        "benefits": parsed.get("benefits", ""),
                        "steps_to_apply": parsed.get("steps_to_apply", []),
                        "required_documents": parsed.get("required_documents", [])
                    }
                elif isinstance(parsed, list):
                    # If it's a list, return it as steps
                    return {
                        "why_you_qualify": f"Based on your profile (age {profile.get('age')}, income ₹{profile.get('income', 0):,.0f}, {profile.get('occupation')} from {profile.get('state')}), you may qualify for {scheme_name}.",
                        "benefits": "Please check official scheme portal for benefits.",
                        "steps_to_apply": parsed if parsed else [],
                        "required_documents": []
                    }
        except (json.JSONDecodeError, AttributeError):
            pass
        
        # If parsing fails, return raw response wrapped
        return self._generate_application_guide_fallback(scheme_name, profile)

    def _generate_application_guide_fallback(self, scheme_name: str, profile: Dict) -> Dict:
        """Generate fallback application guide without AI"""
        age = profile.get('age', 0) if profile else 0
        income = profile.get('income', 0) if profile else 0
        occupation = profile.get('occupation', 'citizen') if profile else 'citizen'
        state = profile.get('state', 'your state') if profile else 'your state'
        
        return {
            "why_you_qualify": f"Based on your profile as a {occupation} aged {age} from {state} with annual income of ₹{income:,.0f}, you should check the official eligibility criteria for {scheme_name}.",
            "benefits": "Please visit the official government portal to get accurate benefits information for this scheme.",
            "steps_to_apply": [
                "1. Visit the official government scheme portal",
                "2. Check eligibility criteria for this scheme",
                "3. Gather required documents (Aadhaar, income certificate, bank account)",
                "4. Fill the application form online",
                "5. Submit and note your application reference number"
            ],
            "required_documents": [
                "Aadhaar Card",
                "Income Certificate",
                "Bank Account Details",
                "Passport Size Photos",
                "Residence Proof"
            ]
        }

