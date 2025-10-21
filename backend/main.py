"""
Analytics Agent - FastAPI Backend

Main entry point for the analytics agent using OpenAI Assistants API.

Architecture:
- FastAPI for HTTP endpoints and SSE streaming
- OpenAI Assistants API for agent orchestration
- Generic MCP integration for data sources
- Session management for conversations
- Audit logging for compliance
"""

import asyncio
import json
import logging
import os
from contextlib import asynccontextmanager
from typing import Optional, Dict

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

from services.mcp_service import MCPService
from services.agent_service import AgentService
from utils.session_manager import SessionManager
from utils.tracing import trace

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    """Application settings"""
    host: str = "0.0.0.0"
    port: int = 8000
    allowed_origins: str = "http://localhost:3000,http://localhost:3002"
    openai_api_key: str
    mcp_config_path: str = "./config/mcp_config.json"
    chat_log_path: str = "./chat_logs.jsonl"
    log_level: str = "INFO"
    
    model_config = {"env_file": ".env", "extra": "allow"}


settings = Settings()

# Global services
mcp_service: Optional[MCPService] = None
session_manager: Optional[SessionManager] = None
active_agents: Dict[str, AgentService] = {}  # session_id -> AgentService


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown logic"""
    global mcp_service, session_manager
    
    # Startup
    logger.info("Starting Analytics Agent...")
    
    # Initialize MCP service
    mcp_service = MCPService(settings.mcp_config_path)
    await mcp_service.initialize()
    logger.info(f"MCP service initialized with {len(mcp_service.servers)} server(s)")
    
    # Initialize session manager
    session_manager = SessionManager(settings.chat_log_path)
    logger.info("Session manager initialized")
    
    yield
    
    # Shutdown
    logger.info("Shutting down...")
    
    # Cleanup active agents
    for agent in active_agents.values():
        try:
            await agent.cleanup()
        except Exception as e:
            logger.error(f"Error cleaning up agent: {e}")
    
    # Close MCP connections
    if mcp_service:
        await mcp_service.close()
    
    logger.info("Shutdown complete")


# Create FastAPI app
app = FastAPI(
    title="Analytics Agent v2",
    description="Self-service analytics with OpenAI and MCP",
    version="2.0.0",
    lifespan=lifespan
)

# Add CORS
origins = settings.allowed_origins.split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request/Response Models
class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None


class SessionDeleteResponse(BaseModel):
    status: str
    session_id: str


# Endpoints

@app.get("/health")
async def health():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "mcp_servers": len(mcp_service.servers) if mcp_service else 0,
        "active_sessions": len(session_manager.sessions) if session_manager else 0
    }


@app.get("/api/tools")
async def list_tools():
    """List all available MCP tools"""
    if not mcp_service:
        raise HTTPException(status_code=503, detail="MCP service not initialized")
    
    tools = await mcp_service.list_tools()
    return {
        "tools": tools,
        "count": len(tools)
    }


@app.post("/api/chat/stream")
async def chat_stream(request: ChatRequest):
    """
    Main chat endpoint with Server-Sent Events streaming.
    
    Streams events:
    - session_start: New session created
    - agent_ready: Agent initialized with tools
    - tool_call: Agent calling a tool
    - tool_response: Tool execution result
    - chunk: Streaming response text (if available)
    - final: Complete response
    - error: Error occurred
    """
    
    async def event_generator():
        agent_service: Optional[AgentService] = None
        
        # Wrap entire request in a trace
        with trace(
            "Analytics Agent Chat",
            group_id=request.session_id,
            metadata={"message_preview": request.message[:100]}
        ):
            try:
                # Step 1: Get or create session
                session_id = request.session_id
                if not session_id or session_id not in session_manager.sessions:
                    # New session
                    session_id = session_manager.generate_session_id()
                    
                    # Create agent for this session
                    agent_service = AgentService(
                        mcp_service=mcp_service,
                        api_key=settings.openai_api_key,
                        model="gpt-4o"
                    )
                    
                    yield f"event: session_start\n"
                    yield f"data: {json.dumps({'session_id': session_id})}\n\n"
                    
                    logger.info(f"Initializing agent for session: {session_id}")
                    # Initialize agent (discovers tools, loads prompts)
                    await agent_service.initialize(session_id)
                    logger.info(f"Agent initialized for session: {session_id}")
                    
                    # Create OpenAI thread
                    thread = await agent_service.create_thread()
                    
                    # Store session
                    session_manager.create_session(session_id, thread.id)
                    active_agents[session_id] = agent_service
                    
                    yield f"event: agent_ready\n"
                    yield f"data: {json.dumps({'tools_count': len(agent_service.tool_registry)})}\n\n"
                else:
                    # Existing session
                    agent_service = active_agents.get(session_id)
                    if not agent_service:
                        raise HTTPException(status_code=404, detail="Session expired")
                
                session_data = session_manager.get_session(session_id)
                thread_id = session_data["thread_id"]
                
                # Step 2: Send user message
                await agent_service.send_message(thread_id, request.message)
                
                # Step 3: Run assistant with streaming events
                async def event_callback(event_type: str, data: dict):
                    """Callback for agent events"""
                    yield f"event: {event_type}\n"
                    yield f"data: {json.dumps(data)}\n\n"
                
                # Create event queue for streaming
                event_queue = asyncio.Queue()
                
                async def queue_callback(event_type: str, data: dict):
                    await event_queue.put((event_type, data))
                
                # Run assistant in background task
                async def run_agent():
                    try:
                        result = await agent_service.run_assistant(
                            thread_id=thread_id,
                            event_callback=queue_callback
                        )
                        await event_queue.put(("final", result))
                    except Exception as e:
                        await event_queue.put(("error", {"error": str(e)}))
                    finally:
                        await event_queue.put(("done", {}))
                
                task = asyncio.create_task(run_agent())
                
                # Stream events from queue
                while True:
                    event_type, data = await event_queue.get()
                    
                    if event_type == "done":
                        break
                    
                    # Ensure data is properly JSON serializable
                    try:
                        data_json = json.dumps(data, ensure_ascii=False)
                        yield f"event: {event_type}\n"
                        yield f"data: {data_json}\n\n"
                    except (TypeError, ValueError) as e:
                        logger.error(f"Failed to serialize event data: {e}")
                        # Send error event instead
                        yield f"event: error\n"
                        yield f"data: {json.dumps({'error': 'Failed to serialize response'})}\n\n"
                        break
                    
                    # If final response, log it
                    if event_type == "final":
                        await session_manager.log_interaction(
                            session_id=session_id,
                            user_prompt=request.message,
                            ai_response=data.get("response", ""),
                            metadata={
                                "run_id": data.get("run_id"),
                                "usage": data.get("usage", {})
                            }
                        )
                
                await task
                
            except Exception as e:
                logger.error(f"Error in chat stream: {e}", exc_info=True)
                yield f"event: error\n"
                yield f"data: {json.dumps({'error': str(e)})}\n\n"
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )


@app.delete("/api/session/{session_id}")
async def delete_session(session_id: str):
    """Delete a session and cleanup resources"""
    if session_id not in session_manager.sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    
    # Cleanup agent
    if session_id in active_agents:
        agent = active_agents[session_id]
        await agent.cleanup()
        del active_agents[session_id]
    
    # Delete session
    session_manager.delete_session(session_id)
    
    return SessionDeleteResponse(status="deleted", session_id=session_id)


@app.get("/api/sessions")
async def list_sessions():
    """List all active sessions"""
    return {
        "sessions": list(session_manager.sessions.values()),
        "count": len(session_manager.sessions)
    }


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=True,
        log_level=os.getenv("LOG_LEVEL", "info").lower()
    )
