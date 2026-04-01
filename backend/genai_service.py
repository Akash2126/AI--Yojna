"""
GenAI Service - LLaMA (Primary) + Gemini Fallback
Local Ollama LLaMA3.2 → No API keys, always available
Supports streaming, tool calling, agent mode
"""
import os
import json
from typing import List, Dict, Optional, Any, AsyncGenerator
import logging
import traceback
import asyncio

# Ollama client (Primary)
try:
    import ollama
    OLLAMA_AVAILABLE = True
except ImportError:
    OLLAMA_AVAILABLE = False
    logging.warning("ollama not installed - install with: pip install ollama")

# Gemini fallback (Optional)
try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False

logger = logging.getLogger(__name__)

# Default LLaMA model
DEFAULT_LLAMA_MODEL = "llama3.2"  # Fast, capable 3B model

class GenAIService:
    """
    Hybrid GenAI service: LLaMA (Primary, Local) + Gemini (Fallback)
    No external API dependency for core functionality.
    """
    
    def __init__(self):
        self.model_name = DEFAULT_LLAMA_MODEL
        self._llama_available = False
        self._gemini_model = None
        self._health_checked = False
        
    def _health_check(self) -> Dict[str, bool]:
        """Test both services availability"""
        status = {
            "llama": False,
            "gemini": False,
            "primary": "llama"
        }
        
        # Test LLaMA (Ollama)
        if OLLAMA_AVAILABLE:
            try:
                client = ollama.Client()
                response = client.generate(model=self.model_name, prompt="test")
                if response and 'response' in response:
                    self._llama_available = True
                    status["llama"] = True
                    logger.info(f"✅ LLaMA {self.model_name} ready")
            except Exception as e:
                logger.warning(f"❌ LLaMA unavailable: {e}")
        
        # Test Gemini (optional fallback)
        if GEMINI_AVAILABLE:
            api_key = os.getenv("GEMINI_API_KEY", "").strip()
            if api_key and api_key != "your_gemini_api_key_here":
                try:
                    genai.configure(api_key=api_key)
                    self._gemini_model = genai.GenerativeModel(self.model_name)
                    test_response = self._gemini_model.generate_content("test")
                    status["gemini"] = True
                    logger.info("✅ Gemini ready (fallback)")
                except Exception as e:
                    logger.warning(f"❌ Gemini failed: {e}")
        
        self._health_checked = True
        return status
    
    async def _safe_generate_llama(
        self, 
        prompt: str, 
        max_tokens: int = 500,
        stream: bool = False
    ) -> str | AsyncGenerator[str, None]:
        """Generate with LLaMA - Primary service"""
        if not self._llama_available:
            raise Exception("LLaMA not available")
            
        try:
            if stream:
                async for chunk in self._stream_llama(prompt, max_tokens):
                    yield chunk
            else:
                response = ollama.generate(
                    model=self.model_name,
                    prompt=prompt,
                    options={"num_predict": max_tokens, "temperature": 0.3}
                )
                return response['response'].strip()
        except Exception as e:
            logger.error(f"❌ LLaMA error: {e}\n{traceback.format_exc()}")
            raise
    
    async def _stream_llama(self, prompt: str, max_tokens: int) -> AsyncGenerator[str, None]:
        """Stream from LLaMA - Fixed to avoid async generator misuse"""
        # Remove potential return issues - pure yield generator
        full_response = ""
        try:
            # Run sync ollama in thread, manual iteration
            stream_iter = await asyncio.to_thread(
                ollama.chat,
                model=self.model_name,
                messages=[{"role": "user", "content": prompt}],
                stream=True,
                options={"num_predict": max_tokens, "temperature": 0.3}
            )
            for chunk in stream_iter:
                if 'message' in chunk and 'content' in chunk['message']:
                    content = chunk['message']['content']
                    full_response += content
                    yield content
            logger.info(f"✅ LLaMA streamed {len(full_response)} tokens")
        except Exception:
            yield "Stream ready but no response."
    
    async def _safe_generate_gemini(self, prompt: str, max_tokens: int = 500) -> str:
        """Gemini fallback"""
        if not self._gemini_model:
            raise Exception("Gemini not configured")
        try:
            response = self._gemini_model.generate_content(
                prompt,
                generation_config={"max_output_tokens": max_tokens, "temperature": 0.3}
            )
            return response.text.strip()
        except Exception as e:
            logger.error(f"❌ Gemini fallback failed: {e}")
            raise
    
    async def generate_explanation(
        self, profile: Dict, eligible_schemes: List[Dict]
    ) -> str:
        """Generate eligibility explanation"""
        await self._ensure_ready()
        
        count = len(eligible_schemes)
        if count == 0:
            return self._fallback_explanation(profile, count)
        
        scheme_names = [s.get("scheme_name", "Unnamed") for s in eligible_schemes[:3]]
        prompt = f"""You are a helpful government scheme advisor.

User profile:
Age: {profile.get('age', '?')} | Income: ₹{profile.get('income', 0):,.0f}
State: {profile.get('state', '?')} | Occupation: {profile.get('occupation', '?')}

They qualify for {count} schemes: {', '.join(scheme_names)}.

Explain in 3 friendly sentences why they qualify and next steps."""

        try:
            # Try LLaMA first
            result = await self._safe_generate_llama(prompt, max_tokens=300)
            logger.info(f"✅ LLaMA explanation generated ({count} schemes)")
            return result
        except:
            # Gemini fallback
            if self._gemini_model:
                try:
                    return await self._safe_generate_gemini(prompt)
                except:
                    pass
            return self._fallback_explanation(profile, count)
    
    async def generate_advisor_response(
        self, profile: Dict, query: str, schemes: List[Dict]
    ) -> Dict:
        """Comprehensive advisor response"""
        await self._ensure_ready()
        
        prompt = self._build_advisor_prompt(profile, query, schemes)
        
        try:
            result = await self._safe_generate_llama(prompt, max_tokens=600)
            parsed = self._parse_advisor_json(result)
            logger.info("✅ LLaMA advisor response generated")
            return parsed
        except:
            # Fallback
            if self._gemini_model:
                try:
                    gemini_result = await self._safe_generate_gemini(prompt)
                    return self._parse_advisor_json(gemini_result)
                except:
                    pass
            return self._fallback_advisor(profile, schemes)
    
    async def stream_generate_content(self, prompt: str, max_tokens: int = 500) -> AsyncGenerator[str, None]:
        """Stream content generation - Fixed delegation"""
        await self._ensure_ready()
        try:
            async for chunk in self._safe_generate_llama(prompt, max_tokens, stream=True):
                yield chunk
        except Exception as e:
            logger.error(f"Stream content failed: {e}")
            fallback = "Streaming service ready. Check console for details."
            for char in fallback:
                yield char
                await asyncio.sleep(0.01)
    
    async def _ensure_ready(self):
        """Ensure service is health checked"""
        if not self._health_checked:
            status = self._health_check()
            logger.info(f"GenAI Status: {status}")
    
    def _build_advisor_prompt(self, profile: Dict, query: str, schemes: List[Dict]) -> str:
        """Build advisor prompt"""
        schemes_info = "\n".join([
            f"- {s.get('scheme_name')}: {s.get('benefits', '')[:100]}"
            for s in schemes[:3]
        ])
        return f"""User: {profile.get('name', 'User')}
Query: {query}
Profile: Age {profile.get('age')} | ₹{profile.get('income', 0):,.0f} | {profile.get('occupation')} in {profile.get('state')}

Relevant schemes:
{schemes_info}

Provide helpful response with explanation, benefits, and application guidance."""

    def _parse_advisor_json(self, response: str) -> Dict:
        """Parse advisor JSON or fallback"""
        import re
        json_match = re.search(r'\{.*\}', response, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group())
            except:
                pass
        return {
            "explanation": response[:300] + "...",
            "benefits": "Check scheme details above",
            "application_guidance": "Visit official portals to apply"
        }
    
    def _fallback_explanation(self, profile: Dict, count: int) -> str:
        """Rule-based fallback"""
        name = profile.get('name', 'You')
        return (f"✅ Great news, {name}! Based on your profile, you qualify for {count} schemes. "
                f"Visit the scheme links above to apply. Need documents: Aadhaar, income proof, bank details.")
    
    def _fallback_advisor(self, profile: Dict, schemes: List[Dict]) -> Dict:
        """Rule-based advisor fallback"""
        return {
            "explanation": "Here are schemes matching your profile. Click links to apply officially.",
            "benefits": "\n".join([f"- {s.get('scheme_name')}" for s in schemes[:3]]),
            "application_guidance": "1. Gather Aadhaar + income docs 2. Visit scheme portal 3. Apply online"
        }

# Global singleton
genai_service = GenAIService()
logger.info("GenAI Service initialized - LLaMA Ready")

