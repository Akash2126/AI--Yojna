"""
AI Government Scheme Eligibility Platform - FastAPI Backend
"""

# Load environment variables at startup
from dotenv import load_dotenv
import os

# Load from the backend/.env file (relative to project root)
load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

print("Loaded GEMINI_API_KEY:", os.getenv("GEMINI_API_KEY"))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from typing import Optional, List
import uvicorn
import json
import traceback
import logging

# Global engines with lazy initialization
eligibility_engine = None
advisor_engine = None
rag_pipeline = None

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
import traceback  # Ensure available

def get_eligibility_engine():
    global eligibility_engine
    if eligibility_engine is None:
        from .eligibility_engine import EligibilityEngine
        eligibility_engine = EligibilityEngine()
    return eligibility_engine

def get_advisor_engine():
    global advisor_engine
    if advisor_engine is None:
        from .advisor import AdvisorEngine
        advisor_engine = AdvisorEngine()
    return advisor_engine

def get_rag_pipeline():
    global rag_pipeline
    if rag_pipeline is None:
        from .rag_pipeline import RAGPipeline
        rag_pipeline = RAGPipeline()
    return rag_pipeline

# Lazy engine initialization to avoid circular imports
# from .eligibility_engine import EligibilityEngine
# from .advisor import AdvisorEngine, clean_scheme_dict
# from .rag_pipeline import RAGPipeline

app = FastAPI(
    title="AI Government Scheme Eligibility Platform",
    description="API for checking government scheme eligibility and providing AI-powered recommendations",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000", "http://localhost:3001", "http://127.0.0.1:3001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# No global engine initialization



class UserProfile(BaseModel):
    name: str = Field(..., description="User's full name")
    age: int = Field(..., ge=0, le=120, description="User's age")
    income: float = Field(..., ge=0, description="Annual income in INR")
    state: str = Field(..., description="State of residence")
    occupation: str = Field(..., description="Student, Farmer, Entrepreneur, or Others")
    category: Optional[str] = Field(None, description="General, SC, ST, OBC")
    gender: Optional[str] = Field(None, description="Male, Female, Other")


class AdvisorQuery(BaseModel):
    user_profile: UserProfile
    query: str = Field(..., description="Natural language query about schemes")
    session_id: Optional[str] = Field(None, description="Session ID for conversation memory")


class SchemeQuery(BaseModel):
    query: str
    top_k: int = Field(default=5, ge=1, le=20)


class ApplicationGuideRequest(BaseModel):
    scheme_name: str = Field(..., description="Name of the scheme to get application guide for")
    user_profile: UserProfile = Field(..., description="User's profile information")


@app.get("/")
async def root():
    return {
        "message": "AI Government Scheme Eligibility Platform API",
        "version": "1.0.0",
        "endpoints": ["/check-eligibility", "/schemes", "/advisor", "/search"]
    }


@app.get("/schemes")
async def get_all_schemes():
    """Get all available government schemes"""
    try:
        from .eligibility_engine import EligibilityEngine
        engine = EligibilityEngine()
        schemes = engine.get_all_schemes()
        return {
            "total": len(schemes),
            "schemes": schemes
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))



@app.get("/schemes/{scheme_id}")
async def get_scheme_by_id(scheme_id: int):
    """Get details of a specific scheme"""
    try:
        from .eligibility_engine import EligibilityEngine
        engine = EligibilityEngine()
        scheme = engine.get_scheme_by_id(scheme_id)
        if not scheme:
            raise HTTPException(status_code=404, detail=f"Scheme with id {scheme_id} not found")
        return scheme
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))



@app.post("/check-eligibility")
async def check_eligibility(profile: UserProfile):
    """Check which schemes a user is eligible for based on their profile"""
    logger.info(f"Eligibility check requested for {profile.name}, age {profile.age}, {profile.state}")
    
    # Safe response structure - NEVER crashes
    response = {
        "user_name": profile.name,
        "total_eligible": 0,
        "eligible_schemes": [],
        "ai_explanation": "Initializing eligibility check...",
        "profile_summary": {
            "age": profile.age,
            "income": profile.income,
            "state": profile.state,
            "occupation": profile.occupation,
            "category": profile.category or "General"
        },
        "debug": {"status": "processing"}
    }
    
    try:
        logger.info(f"🔍 Checking eligibility: {profile.name}, age={profile.age}, income=₹{profile.income:,.0f}, {profile.state}")
        
        # Core eligibility check
        eligibility_engine = get_eligibility_engine()
        result = eligibility_engine.check_eligibility(
            age=profile.age,
            income=profile.income,
            state=profile.state,
            occupation=profile.occupation.lower(),
            category=profile.category,
            gender=profile.gender
        )
        
        response["total_eligible"] = len(result["eligible_schemes"])
        response["eligible_schemes"] = result["eligible_schemes"]
        logger.info(f"✅ Found {len(result['eligible_schemes'])} eligible schemes")
        
        # Safe AI explanation (non-blocking)
        if result["eligible_schemes"]:
            try:
                advisor_engine = get_advisor_engine()
                explanation = await advisor_engine.generate_explanation(
                    profile=profile.dict(),
                    eligible_schemes=result["eligible_schemes"]
                )
                response["ai_explanation"] = explanation
                logger.info(f"✅ AI explanation generated for {len(result['eligible_schemes'])} schemes")
            except Exception as ai_error:
                tb = traceback.format_exc()
                logger.error(f"❌ AI explanation failed: {ai_error}\n{tb}")
                # Fallback explanation
                count = len(result["eligible_schemes"])
                response["ai_explanation"] = (
                    f"✅ Checked your eligibility! You qualify for {count} schemes based on your "
                    f"age ({profile.age}), income (₹{profile.income:,.0f}), and {profile.occupation} status in {profile.state}. "
                    f"Visit official portals via scheme links to apply. AI service temporarily unavailable."
                )
                response["debug"]["ai_error"] = str(ai_error)
        else:
            response["ai_explanation"] = (
                "No schemes matched your exact criteria. Try adjusting your profile or "
                "use the Advisor chat for personalized recommendations."
            )
        
        response["debug"] = {"status": "success"}
        logger.info(f"✅ Eligibility check completed: {response['total_eligible']} schemes")
        
    except Exception as e:
        tb = traceback.format_exc()
        logger.error(f"❌ Eligibility engine failed: {e}\n{tb}")
        response["ai_explanation"] = (
            f"Technical issue during eligibility check. Your profile: age {profile.age}, "
            f"income ₹{profile.income:,.0f}, {profile.state}. "
            "Please try again or use /schemes endpoint."
        )
        response["debug"] = {
            "status": "error", 
            "error": str(e),
            "traceback": tb[:1000]  # Truncated for response size
        }
    
    return response



@app.post("/advisor")
async def get_advisor_recommendations(query: AdvisorQuery):
    """
    Get AI-powered scheme recommendations based on user profile and query.
    
    Returns:
        {
            "schemes": [...],
            "ai_explanation": "generated by Gemini"
        }
    """
    try:
        # Ensure query and profile are never None at the entry point
        query_str = query.query if query.query is not None else ""
        profile_dict = query.user_profile.dict() if query.user_profile else {}
        
        # Use RAG to find relevant schemes
        relevant_schemes = rag_pipeline.search(
            query=query_str,
            user_profile=profile_dict,
            top_k=5
        )

        # Clean scheme names to remove "Loading..." prefixes
        cleaned_schemes = [clean_scheme_dict(s) if isinstance(s, dict) else s for s in relevant_schemes]

        # Generate AI-powered advisor response with explanation
        advisor_response = await advisor_engine.generate_advisor_response(
            profile=query.user_profile.dict(),
            query=query.query,
            schemes=cleaned_schemes
        )

        # Format the response as requested: {schemes: [...], ai_explanation: "..."}
        # Combine all AI-generated content into a single explanation
        ai_explanation = f"{advisor_response.get('explanation', '')}\n\n"
        ai_explanation += f"**Benefits:**\n{advisor_response.get('benefits', '')}\n\n"
        ai_explanation += f"**Application Guidance:**\n{advisor_response.get('application_guidance', '')}"

        return {
            "schemes": cleaned_schemes or [],
            "recommendations": f"{advisor_response.get('explanation', 'No matching schemes found.')}\n\n**Benefits:**\n{advisor_response.get('benefits', 'No benefits available.')}\n\n**Application Guidance:**\n{advisor_response.get('application_guidance', 'Modify your criteria.')}",
            "relevant_schemes": cleaned_schemes or []
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


async def generate_streaming_response(query: AdvisorQuery):
    """
    Generate streaming AI response for the advisor endpoint.
    Yields text chunks as they arrive from Gemini.
    """
    try:
        # Ensure query and profile are never None
        query_str = query.query if query.query is not None else ""
        profile_dict = query.user_profile.dict() if query.user_profile else {}
        
        # Use RAG to find relevant schemes
        relevant_schemes = rag_pipeline.search(
            query=query_str,
            user_profile=profile_dict,
            top_k=5
        )

        # Clean scheme names to remove "Loading..." prefixes
        cleaned_schemes = [clean_scheme_dict(s) if isinstance(s, dict) else s for s in relevant_schemes]

        # First, send the schemes as a JSON header (cleaned)
        yield f"data: {json.dumps({'schemes': cleaned_schemes or []})}\n\n"

        # Stream the AI response with session_id for conversation memory
        async for chunk in advisor_engine.stream_advisor_response(
            profile=query.user_profile.dict(),
            query=query.query,
            schemes=cleaned_schemes,
            session_id=query.session_id
        ):
            yield f"data: {json.dumps({'chunk': chunk})}\n\n"
        
        # Send done signal
        yield f"data: {json.dumps({'done': True})}\n\n"
        
    except Exception as e:
        yield f"data: {json.dumps({'error': str(e)})}\n\n"


@app.post("/advisor/stream")
async def stream_advisor_recommendations(query: AdvisorQuery):
    """
    Stream AI-powered scheme recommendations token by token.
    Uses Server-Sent Events (SSE) for streaming.
    """
    return StreamingResponse(
        generate_streaming_response(query),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        }
    )


@app.post("/search")
async def semantic_search(query: SchemeQuery):
    """Semantic search for schemes using FAISS"""
    try:
        results = rag_pipeline.search(
            query=query.query,
            top_k=query.top_k
        )
        return {
            "query": query.query,
            "results": results,
            "total": len(results)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/application-guide")
async def get_application_guide(request: ApplicationGuideRequest):
    """
    Generate a step-by-step application guide for a specific scheme.
    
    Request body:
    {
        "scheme_name": "Mudra Loan",
        "user_profile": {
            "age": 24,
            "income": 300000,
            "occupation": "entrepreneur",
            "state": "UP"
        }
    }
    
    Returns:
    {
        "scheme_name": "...",
        "application_guide": {
            "why_you_qualify": "...",
            "benefits": "...",
            "steps_to_apply": ["Step 1 ...", "Step 2 ..."],
            "required_documents": ["Aadhaar card", "Income certificate"]
        }
    }
    """
    try:
        guide = await advisor_engine.generate_application_guide(
            scheme_name=request.scheme_name,
            profile=request.user_profile.dict()
        )
        
        return {
            "scheme_name": request.scheme_name,
            "application_guide": guide
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/stats")
async def get_stats():
    """Get platform statistics"""
    try:
        from .eligibility_engine import EligibilityEngine
        engine = EligibilityEngine()
        schemes = engine.get_all_schemes()
        categories = {}
        states = {}
        for scheme in schemes:
            cat = scheme.get("category", "unknown")
            categories[cat] = categories.get(cat, 0) + 1
            state = scheme.get("state", "all")
            states[state] = states.get(state, 0) + 1

        return {
            "total_schemes": len(schemes),
            "categories": categories,
            "states": states
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))



# ==================== Agent Mode Endpoints ====================

@app.post("/advisor/agent")
async def agent_query(query: AdvisorQuery):
    """
    Agent Mode: AI automatically decides which tool to use based on user query.
    
    The AI will:
    1. Analyze the user's question
    2. Select the appropriate tool (check_eligibility, search_schemes, or generate_application_guide)
    3. Execute the tool
    4. Generate a final response based on the tool result
    
    This provides a more intelligent and conversational experience.
    """
    try:
        # Ensure query and profile are never None at the entry point
        query_str = query.query if query.query is not None else ""
        profile_dict = query.user_profile.dict() if query.user_profile else {}
        
        # Use Agent Mode to handle the query
        result = await advisor_engine.handle_agent_query(
            query=query_str,
            profile=profile_dict,
            session_id=query.session_id
        )
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


async def generate_agent_streaming_response(query: AdvisorQuery):
    """
    Generate streaming AI response using Agent Mode (tool calling).
    """
    try:
        # Ensure query and profile are never None
        query_str = query.query if query.query is not None else ""
        profile_dict = query.user_profile.dict() if query.user_profile else {}
        
        # First, send a message indicating agent mode is being used
        yield f"data: {json.dumps({'status': 'agent_mode', 'message': 'Using AI Tool Calling to answer your query...'})}\n\n"

        # Stream the Agent Mode response
        async for chunk in advisor_engine.stream_advisor_response(
            profile=query.user_profile.dict(),
            query=query.query,
            schemes=[],  # Empty - will be determined by agent
            session_id=query.session_id,
            use_agent_mode=True  # Force agent mode
        ):
            yield f"data: {json.dumps({'chunk': chunk})}\n\n"
        
        # Send done signal
        yield f"data: {json.dumps({'done': True})}\n\n"
        
    except Exception as e:
        yield f"data: {json.dumps({'error': str(e)})}\n\n"


@app.post("/advisor/agent/stream")
async def stream_agent_query(query: AdvisorQuery):
    """
    Stream AI-powered response using Agent Mode (tool calling).
    Uses Server-Sent Events (SSE) for streaming.
    
    The AI will automatically:
    1. Decide which tool to use based on your question
    2. Execute the tool (check eligibility, search schemes, or generate guide)
    3. Provide a personalized response based on the result
    """
    return StreamingResponse(
        generate_agent_streaming_response(query),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        }
    )


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)

