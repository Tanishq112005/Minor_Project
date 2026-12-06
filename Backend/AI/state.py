from typing import Annotated, Any, Dict, List, Optional
from pydantic import BaseModel, Field
from langgraph.graph.message import add_messages
from typing_extensions import TypedDict


class AgentState(TypedDict):
    """LangGraph state representation for the AI chatbot session."""

    messages: Annotated[List[Any], add_messages]
    session_id: str
    user_name: str
    user_id: Optional[str]
    retrieved_context: Optional[str]
    metadata: Optional[Dict[str, Any]]


class AIChatRequest(BaseModel):
    """Input payload for communicating with the AI chatbot."""

    message: str = Field(..., min_length=1, description="User prompt or question")
    session_id: Optional[str] = Field(
        None, description="Unique session ID to maintain conversation thread"
    )
    user_name: Optional[str] = Field(
        None, description="Name of the user for personalization"
    )
    user_id: Optional[str] = Field(
        None, description="Optional user ID for chat persistence in database"
    )


class AIChatResponse(BaseModel):
    """Output payload from the AI chatbot."""

    response: str = Field(..., description="Markdown-formatted response from the AI")
    session_id: str = Field(..., description="Active session ID")
    user_name: str = Field(..., description="User name addressed in conversation")
    sources: Optional[List[str]] = Field(
        default=None, description="Sources or vector DB matches used in answer"
    )
    model: str = Field(
        default="google/gemini-2.0-flash-exp:free",
        description="LLM used for generation",
    )


class SeedKnowledgeResponse(BaseModel):
    """Response returned after indexing IIIT Bhagalpur knowledge into vector DB."""

    status: str
    documents_indexed: int
    namespace: str


class TTSRequest(BaseModel):
    """Input payload for ElevenLabs text-to-speech synthesis."""

    text: str = Field(..., min_length=1, max_length=5000, description="Text to convert to speech")
    voice_id: Optional[str] = Field(None, description="Optional ElevenLabs voice ID override")
    model_id: Optional[str] = Field(None, description="Optional ElevenLabs model ID override")


class STTResponse(BaseModel):
    """Output payload for ElevenLabs speech-to-text transcription."""

    text: str = Field(..., description="Transcribed text from audio")
    language_code: Optional[str] = Field(None, description="Detected or specified language code")
