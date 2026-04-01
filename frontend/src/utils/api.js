import axios from "axios";

const API_BASE_URL = process.env.REACT_APP_API_URL || "http://localhost:8003";

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    "Content-Type": "application/json",
  },
});

// Request interceptor
api.interceptors.request.use(
  (config) => config,
  (error) => Promise.reject(error)
);

// Response interceptor
api.interceptors.response.use(
  (response) => response.data,
  (error) => {
    console.error("API Error:", error.response?.data || error.message);
    const message = error.response?.data?.detail || error.message || "Something went wrong";
    return Promise.reject(new Error(message));
  }
);

export const checkEligibility = (profile) => api.post("/check-eligibility", profile);

export const getAllSchemes = () => api.get("/schemes");

export const getSchemeById = (id) => api.get(`/schemes/${id}`);

export const getAdvisorRecommendations = (userProfile, query) =>
  api.post("/advisor", { user_profile: userProfile, query });

export const streamAdvisorRecommendations = (userProfile, query, sessionId, onChunk, onDone, onError) => {
  const url = `/advisor/stream`;
  
  fetch(url, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ user_profile: userProfile, query, session_id: sessionId }),
  })
    .then((response) => {
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      
      const reader = response.body.getReader();
      const decoder = new TextDecoder("utf-8");
      
      const readStream = () => {
        reader.read().then(({ done, value }) => {
          if (done) {
            if (onDone) onDone();
            return;
          }
          
          const chunk = decoder.decode(value);
          const lines = chunk.split("\n");
          
          for (const line of lines) {
            if (line.startsWith("data: ")) {
              try {
                const data = JSON.parse(line.slice(6));
                
                if (data.schemes && onChunk) {
                  // First message contains schemes
                  onChunk({ type: "schemes", data: data.schemes });
                } else if (data.chunk && onChunk) {
                  // Streaming content
                  onChunk({ type: "chunk", data: data.chunk });
                } else if (data.done && onDone) {
                  // Done signal
                  onDone();
                } else if (data.error && onError) {
                  // Error
                  onError(new Error(data.error));
                }
              } catch (e) {
                console.error("Failed to parse SSE data:", e);
              }
            }
          }
          
          readStream();
        });
      };
      
      readStream();
    })
    .catch((error) => {
      if (onError) onError(error);
    });
};

export const semanticSearch = (query, topK = 5) =>
  api.post("/search", { query, top_k: topK });

export const getStats = () => api.get("/stats");

export const getApplicationGuide = (schemeName, userProfile) =>
  api.post("/application-guide", { scheme_name: schemeName, user_profile: userProfile });

export default api;
