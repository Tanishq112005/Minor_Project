import asyncio
import json
import logging
import uuid
from typing import Any, AsyncIterator, Dict, List, Optional
from AI.checkpointer import checkpointer
from AI.prompts import (
    IIIT_BHAGALPUR_KNOWLEDGE_BASE,
    MITRA_SYSTEM_PROMPT,
    build_system_prompt,
)
from AI.state import AgentState
from Chat.chat_producer import chat_producer
from config.model import openrouter_client
from config.pinecone_client import pinecone_client
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph

logger = logging.getLogger(__name__)

KNOWLEDGE_NAMESPACE = "iiit_bhagalpur"
_knowledge_seeded = False


def seed_iiit_bhagalpur_knowledge(force: bool = False) -> int:
    """Seed dynamic factual knowledge into the vector database if defined."""
    global _knowledge_seeded
    if _knowledge_seeded and not force:
        return len(IIIT_BHAGALPUR_KNOWLEDGE_BASE)

    if not IIIT_BHAGALPUR_KNOWLEDGE_BASE:
        _knowledge_seeded = True
        return 0

    try:
        items = []
        for doc in IIIT_BHAGALPUR_KNOWLEDGE_BASE:
            items.append({
                "id": doc["id"],
                "text": doc["text"],
                "metadata": doc.get("metadata", {}),
            })
        pinecone_client.upsert_texts(items=items, namespace=KNOWLEDGE_NAMESPACE)
        _knowledge_seeded = True
        logger.info(
            f"Successfully indexed {len(items)} facts into vector database namespace '{KNOWLEDGE_NAMESPACE}'."
        )
        return len(items)
    except Exception as e:
        logger.warning(f"Failed to seed knowledge into vector DB: {e}")
        return 0


# Automatically seed knowledge on load
seed_iiit_bhagalpur_knowledge()


def retrieve_context_node(state: AgentState) -> Dict[str, Any]:
    """Retrieve relevant IIIT Bhagalpur facts from vector database based on user query."""
    messages = state.get("messages", [])
    if not messages:
        return {"retrieved_context": ""}

    last_user_msg = messages[-1]
    query = (
        last_user_msg.content
        if hasattr(last_user_msg, "content")
        else str(last_user_msg)
    )

    try:
        matches = pinecone_client.search_by_text(
            query_text=query,
            top_k=4,
            namespace=KNOWLEDGE_NAMESPACE,
        )

        formatted_facts: List[str] = []
        sources: List[str] = []
        for i, m in enumerate(matches):
            text = m.get("metadata", {}).get("text", "")
            title = m.get("metadata", {}).get("title", f"Fact {i+1}")
            score = m.get("score", 0.0)
            if text:
                formatted_facts.append(f"**[{title}]** (Relevance: {score:.2f}):\n{text}")
                sources.append(title)

        retrieved_text = "\n\n".join(formatted_facts)
        return {
            "retrieved_context": retrieved_text,
            "metadata": {"sources": sources},
        }
    except Exception as e:
        logger.warning(f"Vector search failed during context retrieval: {e}")
        return {"retrieved_context": "", "metadata": {"sources": []}}


def generate_response_node(state: AgentState) -> Dict[str, Any]:
    """Generate final Markdown-formatted response from LangChain OpenRouter LLM."""
    user_name = state.get("user_name", "Student")
    retrieved_context = state.get("retrieved_context", "")
    history = state.get("messages", [])

    system_prompt = build_system_prompt(
        user_name=user_name,
        retrieved_context=retrieved_context,
    )

    messages: List[BaseMessage] = [SystemMessage(content=system_prompt)]
    for msg in history:
        if isinstance(msg, BaseMessage):
            messages.append(msg)
        elif isinstance(msg, dict):
            content = msg.get("content", "")
            if msg.get("role") == "user":
                messages.append(HumanMessage(content=content))
            else:
                messages.append(AIMessage(content=content))

    if openrouter_client.is_configured():
        try:
            llm = openrouter_client.get_llm(temperature=0.6)
            ai_response = llm.invoke(messages)
            content = ai_response.content if hasattr(ai_response, "content") else str(ai_response)
        except Exception as e:
            logger.warning(f"OpenRouter invocation failed ({e}). Using local fallback response.")
            content = _generate_local_fallback(
                query=history[-1].content if history else "",
                user_name=user_name,
                retrieved_context=retrieved_context,
            )
    else:
        content = _generate_local_fallback(
            query=history[-1].content if history else "",
            user_name=user_name,
            retrieved_context=retrieved_context,
        )

    return {"messages": [AIMessage(content=content)]}


def _generate_local_fallback(query: str, user_name: str, retrieved_context: str) -> str:
    """Intelligent local fallback response formatted in GitHub Markdown."""
    intro = (
        f"Hello **{user_name}**! I am **Mitra (मित्र)**, your official AI guide for "
        f"**IIIT Bhagalpur (Indian Institute of Information Technology, Bhagalpur)** — an "
        f"Institute of National Importance established by the Ministry of Education, Govt. of India."
    )

    if retrieved_context:
        body = (
            f"\n\n### Relevant Facts on IIIT Bhagalpur:\n\n"
            f"{retrieved_context}\n\n"
            f"---\n"
            f"*You can ask me anything about admissions via JEE Main/CSAB, B.Tech programs (CSE, ECE, MEA, DSAI), "
            f"the 50-acre permanent Sabour campus, high placement records, or campus life at IIIT Bhagalpur!*"
        )
    else:
        body = (
            f"\n\n### Key Highlights of IIIT Bhagalpur:\n"
            f"- **Institution**: Institute of National Importance (INI) under Ministry of Education, Govt. of India.\n"
            f"- **Campus**: 50-acre permanent campus at Sabour, Bhagalpur, along the banks of the sacred River Ganga.\n"
            f"- **Degree Programs**: B.Tech in CSE, ECE, Mechatronics & Automation (MEA), and Mathematics & Computing (MnC).\n"
            f"- **Admissions**: Through JEE Main via JoSAA and CSAB counseling.\n"
            f"- **Placements**: Top offers up to 39+ LPA with leading recruiters like Amazon, Microsoft, Intuit, Samsung, Infosys.\n"
            f"- **Flagship Fests**: *Enygma* (Annual Techno-Cultural Fest) and *Aagaz* (Sports Fest).\n\n"
            f"Feel free to ask any specific question about courses, admissions, cutoffs, or campus facilities!"
        )
    return intro + body


# Build StateGraph
def create_ai_graph():
    builder = StateGraph(AgentState)
    builder.add_node("retrieve_context", retrieve_context_node)
    builder.add_node("generate_response", generate_response_node)

    builder.add_edge(START, "retrieve_context")
    builder.add_edge("retrieve_context", "generate_response")
    builder.add_edge("generate_response", END)

    return builder.compile(checkpointer=checkpointer)


ai_graph = create_ai_graph()


def run_agent(
    message: str,
    session_id: Optional[str] = None,
    user_name: Optional[str] = None,
    user_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Synchronously execute the AI agent and return complete response,

    incorporating past conversation history from MongoDB and vector context,
    then publishing the conversation turn to the Chat Producer queue.
    """
    sid = session_id or f"session_{uuid.uuid4().hex[:12]}"
    uname = user_name or "Student"
    uid = user_id or uname

    # Load prior conversation history from MongoDB to guarantee continuity
    from Chat.repostories import chat_repository
    chat_doc = chat_repository.get_chat_by_id(sid, user_id=uid)
    history_messages: List[BaseMessage] = []
    if chat_doc and "messages" in chat_doc:
        for turn in chat_doc["messages"]:
            h = turn.get("human_message")
            a = turn.get("ai_response")
            if h:
                history_messages.append(HumanMessage(content=h))
            if a:
                history_messages.append(AIMessage(content=a))

    config = {"configurable": {"thread_id": sid}}
    initial_input = {
        "messages": history_messages + [HumanMessage(content=message)],
        "session_id": sid,
        "user_name": uname,
        "user_id": uid,
    }

    result = ai_graph.invoke(initial_input, config=config)
    last_msg = result["messages"][-1]
    response_text = last_msg.content if hasattr(last_msg, "content") else str(last_msg)
    sources = result.get("metadata", {}).get("sources", [])

    # Publish turn to Chat persistence queue (RabbitMQ -> MongoDB)
    try:
        chat_producer.send_chat_turn(
            chat_session_id=sid,
            user_id=uid,
            human_message=message,
            ai_response=response_text,
            metadata={
                "sources": sources,
                "model": openrouter_client.model_name,
            },
        )
    except Exception as e:
        logger.warning(f"Failed to queue chat persistence task in run_agent: {e}")

    return {
        "response": response_text,
        "session_id": sid,
        "user_name": uname,
        "user_id": uid,
        "sources": sources,
        "model": openrouter_client.model_name,
    }


async def run_agent_stream(
    message: str,
    session_id: Optional[str] = None,
    user_name: Optional[str] = None,
    user_id: Optional[str] = None,
) -> AsyncIterator[str]:
    """Execute the AI agent and stream SSE formatted tokens in real time.

    Yields Server-Sent Events (SSE) standard data packets:
    - data: {"type": "start", "session_id": "...", "user_name": "..."}\n\n
    - data: {"type": "sources", "sources": [...]}\n\n
    - data: {"type": "chunk", "content": "..."}\n\n
    - data: {"type": "done"}\n\n
    - data: [DONE]\n\n

    Upon completion of the stream, dispatches the full conversation turn
    to the chat producer queue for persistence in MongoDB.
    """
    sid = session_id or f"session_{uuid.uuid4().hex[:12]}"
    uname = user_name or "Student"
    uid = user_id or uname

    # Load prior conversation history from MongoDB to guarantee continuity
    from Chat.repostories import chat_repository
    chat_doc = chat_repository.get_chat_by_id(sid, user_id=uid)
    history_messages: List[BaseMessage] = []
    if chat_doc and "messages" in chat_doc:
        for turn in chat_doc["messages"]:
            h = turn.get("human_message")
            a = turn.get("ai_response")
            if h:
                history_messages.append(HumanMessage(content=h))
            if a:
                history_messages.append(AIMessage(content=a))

    # Step 1: Send start event
    yield f"data: {json.dumps({'type': 'start', 'session_id': sid, 'user_name': uname})}\n\n"

    # Step 2: Retrieve facts from Vector DB
    retrieval_res = retrieve_context_node({
        "messages": history_messages + [HumanMessage(content=message)],
        "session_id": sid,
        "user_name": uname,
        "user_id": uid,
    })
    retrieved_context = retrieval_res.get("retrieved_context", "")
    sources = retrieval_res.get("metadata", {}).get("sources", [])

    if sources:
        yield f"data: {json.dumps({'type': 'sources', 'sources': sources})}\n\n"

    # Step 3: Stream generated response and collect full response tokens
    system_prompt = build_system_prompt(user_name=uname, retrieved_context=retrieved_context)
    accumulated_tokens: List[str] = []

    # If OpenRouter is configured with a real API key, stream tokens
    if openrouter_client.is_configured():
        try:
            llm = openrouter_client.get_llm(temperature=0.6, streaming=True)
            messages = (
                [SystemMessage(content=system_prompt)]
                + history_messages
                + [HumanMessage(content=message)]
            )
            async for chunk in llm.astream(messages):
                token = chunk.content if hasattr(chunk, "content") else str(chunk)
                if token:
                    accumulated_tokens.append(token)
                    yield f"data: {json.dumps({'type': 'chunk', 'content': token})}\n\n"
        except Exception as e:
            logger.warning(f"Live streaming failed ({e}), streaming fallback.")
            fallback_text = _generate_local_fallback(message, uname, retrieved_context)
            for word in fallback_text.split(" "):
                w = word + " "
                accumulated_tokens.append(w)
                yield f"data: {json.dumps({'type': 'chunk', 'content': w})}\n\n"
                await asyncio.sleep(0.02)
    else:
        # Stream markdown words with smooth typing animation
        fallback_text = _generate_local_fallback(message, uname, retrieved_context)
        for word in fallback_text.split(" "):
            w = word + " "
            accumulated_tokens.append(w)
            yield f"data: {json.dumps({'type': 'chunk', 'content': w})}\n\n"
            await asyncio.sleep(0.015)

    # Step 4: Publish completed stream to chat persistence queue
    complete_response = "".join(accumulated_tokens).strip()
    try:
        chat_producer.send_chat_turn(
            chat_session_id=sid,
            user_id=uid,
            human_message=message,
            ai_response=complete_response,
            metadata={
                "sources": sources,
                "model": openrouter_client.model_name,
            },
        )
    except Exception as e:
        logger.warning(f"Failed to queue chat persistence task in run_agent_stream: {e}")

    # Step 5: Finalize stream
    yield f"data: {json.dumps({'type': 'done', 'session_id': sid})}\n\n"
    yield "data: [DONE]\n\n"
