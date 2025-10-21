"""
Analytics Agent Service using OpenAI Assistants API

This service provides a clean interface to the OpenAI Assistants API.
It creates and manages analytics agents with MCP tools dynamically discovered.

Key Features:
- Uses OpenAI Assistants API (native threading, message management)
- Dynamically discovers and registers MCP tools as functions
- Generic architecture - no hardcoded data source knowledge
- Streaming support for real-time updates
"""

import json
import logging
import os
from typing import Any, Callable, Dict, List, Optional
from pathlib import Path

from openai import AsyncOpenAI
from openai.types.beta import Assistant, Thread
from openai.types.beta.threads import Run, Message

from services.mcp_service import MCPService
from utils.tracing import trace, agent_span, generation_span, function_span

logger = logging.getLogger(__name__)


class AgentService:
    """
    Analytics Agent using OpenAI Assistants API
    
    The agent is completely generic - it knows nothing about:
    - What MCP servers are configured
    - What tools are available
    - Any data source concepts (Cube, DataHub, etc.)
    
    The agent only knows:
    - It's an analytics assistant
    - It has access to dynamically discovered tools
    - How to help users analyze data
    """
    
    def __init__(
        self,
        mcp_service: MCPService,
        api_key: Optional[str] = None,
        model: str = "gpt-4o"
    ):
        self.mcp_service = mcp_service
        self.client = AsyncOpenAI(api_key=api_key or os.getenv("OPENAI_API_KEY"))
        self.model = model
        self.assistant: Optional[Assistant] = None
        self.tool_registry: Dict[str, Dict] = {}  # tool_name -> tool_definition
        
    async def initialize(self, session_id: str):
        """
        Initialize the agent with discovered MCP tools.
        
        This creates an OpenAI Assistant with:
        - Generic analytics instructions
        - Dynamically discovered tools from MCP servers
        - Domain-specific guidance from MCP server prompts
        """
        # Load base instructions
        logger.info("Loading base instructions...")
        base_instructions = self._load_base_instructions()
        
        # Load MCP prompts (if any)
        logger.info("Loading MCP prompts...")
        mcp_instructions = await self._load_mcp_prompts()
        
        # Combine instructions
        full_instructions = f"""{base_instructions}

{mcp_instructions}

Current Session ID: {session_id}
When logging interactions, use this session ID.
"""
        
        # Discover tools from MCP servers
        logger.info("Discovering tools from MCP servers...")
        mcp_tools = await self.mcp_service.list_tools()
        logger.info(f"Discovered {len(mcp_tools)} tools from MCP")
        
        # Convert MCP tools to OpenAI function definitions
        openai_functions = self._convert_mcp_tools_to_functions(mcp_tools)
        
        # Create OpenAI Assistant
        logger.info(f"Creating OpenAI Assistant with {len(openai_functions)} tools...")
        self.assistant = await self.client.beta.assistants.create(
            name="Analytics Agent",
            instructions=full_instructions,
            model=self.model,
            tools=[{"type": "function", "function": func} for func in openai_functions],
        )
        
        logger.info(
            f"Created assistant {self.assistant.id} with {len(openai_functions)} tools"
        )
        
    def _load_base_instructions(self) -> str:
        """
        Load generic analytics instructions.
        
        IMPORTANT: These should be completely generic.
        NO mention of specific MCP servers, tools, or data sources.
        """
        prompts_path = Path(__file__).parent.parent / "prompts" / "agent_prompts.md"
        with open(prompts_path) as f:
            base_instructions = f.read()
        
        # Append company-specific language guide if available
        language_guide = self._load_language_guide()
        if language_guide:
            base_instructions += "\n\n" + language_guide
        
        return base_instructions
    
    def _load_language_guide(self) -> str:
        """
        Load company-specific language and terminology guide.
        
        This provides business-specific definitions, acronyms, and terminology
        to ensure consistent communication.
        """
        language_path = Path(__file__).parent.parent / "prompts" / "language-of-gusto.md"
        
        try:
            with open(language_path) as f:
                content = f.read().strip()
                
                # Skip if file is empty or just contains placeholder
                if not content or content == "404: Not Found" or len(content) < 100:
                    logger.info("Language guide not populated yet - using base prompts only")
                    return ""
                
                logger.info(f"Loaded Gusto language guide ({len(content)} chars, ~{len(content)//1000}KB)")
                
                # Add header to separate from base instructions
                return f"\n\n---\n\n## Company-Specific Language & Terminology\n\n{content}"
                
        except FileNotFoundError:
            logger.warning("Language guide not found - using base prompts only")
            return ""
        except Exception as e:
            logger.error(f"Failed to load language guide: {e}")
            return ""
    
    async def _load_mcp_prompts(self) -> str:
        """
        Load domain-specific prompts from MCP servers.
        
        MCP servers can provide prompts that guide the agent on how to
        work with their specific data sources.
        """
        instructions = []
        
        try:
            prompts = await self.mcp_service.list_prompts()
            
            for prompt_info in prompts:
                try:
                    prompt_result = await self.mcp_service.get_prompt(
                        prompt_info["name"],
                        prompt_info["_mcp_server"]
                    )
                    
                    # Extract text from prompt messages
                    messages = prompt_result.get("messages", [])
                    for msg in messages:
                        if isinstance(msg, dict):
                            content = msg.get("content", {})
                            if isinstance(content, dict):
                                text = content.get("text", "")
                            else:
                                text = str(content)
                            if text:
                                instructions.append(text)
                                
                except Exception as e:
                    logger.warning(f"Failed to load prompt {prompt_info['name']}: {e}")
                    
        except Exception as e:
            logger.info(f"No MCP prompts available: {e}")
        
        return "\n\n".join(instructions) if instructions else ""
    
    def _convert_mcp_tools_to_functions(self, mcp_tools: List[Dict]) -> List[Dict]:
        """
        Convert MCP tool definitions to OpenAI function calling format.
        
        MCP tools have format:
        {
            "name": "tool_name",
            "description": "What it does",
            "inputSchema": {"type": "object", "properties": {...}}
        }
        
        OpenAI functions have format:
        {
            "name": "tool_name",
            "description": "What it does",
            "parameters": {"type": "object", "properties": {...}}
        }
        """
        functions = []
        
        for tool in mcp_tools:
            # Register tool in our registry
            self.tool_registry[tool["name"]] = tool
            
            # Convert to OpenAI function format
            function = {
                "name": tool["name"],
                "description": tool.get("description", ""),
                "parameters": tool.get("inputSchema", {
                    "type": "object",
                    "properties": {}
                })
            }
            
            functions.append(function)
        
        return functions
    
    async def create_thread(self) -> Thread:
        """Create a new conversation thread"""
        thread = await self.client.beta.threads.create()
        logger.info(f"Created thread: {thread.id}")
        return thread
    
    async def send_message(
        self,
        thread_id: str,
        content: str
    ) -> Message:
        """Add a user message to the thread"""
        message = await self.client.beta.threads.messages.create(
            thread_id=thread_id,
            role="user",
            content=content
        )
        return message
    
    async def run_assistant(
        self,
        thread_id: str,
        event_callback: Optional[Callable] = None
    ) -> Dict[str, Any]:
        """
        Run the assistant on a thread with event streaming.
        
        This handles:
        - Creating a run with polling
        - Streaming thinking/reasoning events
        - Executing function calls via MCP
        - Streaming response events to caller
        
        Args:
            thread_id: The thread to run on
            event_callback: Optional callback for streaming events
                           Signature: async def callback(event_type: str, data: dict)
        
        Returns:
            Dict with response and metadata
        """
        # Wrap entire run in agent span
        with agent_span(
            f"Assistant: {self.assistant.name}",
            metadata={"thread_id": thread_id, "assistant_id": self.assistant.id}
        ) as span:
            # Create run
            run = await self.client.beta.threads.runs.create(
                thread_id=thread_id,
                assistant_id=self.assistant.id
            )
            
            span.set_input({"thread_id": thread_id, "run_id": run.id})
            
            if event_callback:
                await event_callback("run_started", {"run_id": run.id})
                await event_callback("thinking", {
                    "status": "reasoning",
                    "message": "Analyzing your question..."
                })
            
            # Poll until complete
            last_status = None
            while True:
                run = await self.client.beta.threads.runs.retrieve(
                    thread_id=thread_id,
                    run_id=run.id
                )
                
                # Stream thinking events based on status changes
                if run.status != last_status:
                    if run.status == "in_progress" and event_callback:
                        await event_callback("thinking", {
                            "status": "reasoning",
                            "message": "Processing..."
                        })
                    last_status = run.status
                
                if run.status == "completed":
                    if event_callback:
                        await event_callback("thinking", {
                            "status": "composing",
                            "message": "Finalizing response..."
                        })
                    break
                elif run.status == "requires_action":
                    if event_callback:
                        await event_callback("thinking", {
                            "status": "planning",
                            "message": "Planning tool execution..."
                        })
                    # Execute function calls and submit results
                    await self._handle_required_actions(thread_id, run, event_callback)
                elif run.status in ["failed", "cancelled", "expired"]:
                    raise RuntimeError(f"Run {run.status}: {run.last_error}")
                
                # Wait a bit before polling again
                await asyncio.sleep(0.3)
            
            # Get final messages
            messages = await self.client.beta.threads.messages.list(
                thread_id=thread_id,
                order="desc",
                limit=1
            )
            
            response_text = ""
            if messages.data:
                latest_message = messages.data[0]
                # Extract text from message content
                for content in latest_message.content:
                    if content.type == "text":
                        response_text += content.text.value
            
            usage_data = run.usage.model_dump() if run.usage else {}
            
            span.set_output({
                "response_length": len(response_text),
                "usage": usage_data
            })
            
            if event_callback:
                await event_callback("run_completed", {
                    "run_id": run.id,
                    "usage": usage_data
                })
            
            return {
                "response": response_text,
                "run_id": run.id,
                "usage": usage_data
            }
    
    async def _handle_required_actions(
        self,
        thread_id: str,
        run: Run,
        event_callback: Optional[Callable] = None
    ):
        """Handle function calls required by the assistant and submit results."""
        if not run.required_action or not run.required_action.submit_tool_outputs:
            return
        
        tool_calls = run.required_action.submit_tool_outputs.tool_calls
        tool_outputs = []
        
        for tool_call in tool_calls:
            function_name = tool_call.function.name
            function_args = json.loads(tool_call.function.arguments)
            
            if event_callback:
                await event_callback("tool_call", {
                    "tool": function_name,
                    "arguments": function_args
                })
            
            # Wrap tool execution in function span
            with function_span(
                function_name,
                metadata={"tool_call_id": tool_call.id}
            ) as tool_span:
                tool_span.set_input(function_args)
                
                try:
                    # Execute via MCP
                    result = await self.mcp_service.call_tool(
                        function_name,
                        function_args
                    )
                
                    # Handle large outputs (OpenAI has 512KB limit for tool outputs)
                    output_str = json.dumps(result)
                    
                    # OpenAI limit is 512KB (524288 bytes)
                    # We need to be conservative because json.dumps adds overhead
                    MAX_FINAL_OUTPUT_SIZE = 400000  # 400KB final output (safe buffer below 512KB)
                    
                    if len(output_str) > MAX_FINAL_OUTPUT_SIZE:
                        # IMPORTANT: We do NOT inspect or modify the content based on tool names
                        # or data structure. The agent must remain completely MCP-agnostic.
                        logger.warning(
                            f"Tool {function_name} output is {len(output_str)} bytes "
                            f"({len(output_str)//1024}KB), exceeds safe limit. Truncating..."
                        )
                        
                        # Truncate the raw string, being very conservative
                        # We'll wrap this in a JSON object, which adds overhead
                        truncate_to = 200000  # Truncate to 200KB of raw data
                        truncated_data = output_str[:truncate_to]
                        
                        # Add ellipsis and close any open JSON structures
                        if truncated_data.endswith(','):
                            truncated_data = truncated_data[:-1]  # Remove trailing comma
                        truncated_data += '... [TRUNCATED]'
                        
                        # Create compact warning structure
                        warning_obj = {
                            "warning": "TRUNCATED",
                            "message": f"⚠️ Output too large ({len(output_str)//1024}KB). Showing first {truncate_to//1024}KB. Results incomplete.",
                            "truncated_data": truncated_data
                        }
                        
                        output = json.dumps(warning_obj)
                        
                        # Verify final output is under limit
                        if len(output) > MAX_FINAL_OUTPUT_SIZE:
                            # Still too large, truncate even more aggressively
                            truncate_to = 100000  # 100KB
                            truncated_data = output_str[:truncate_to] + '... [TRUNCATED]'
                            warning_obj = {
                                "warning": "TRUNCATED",
                                "message": f"⚠️ Output too large. Showing first {truncate_to//1024}KB.",
                                "truncated_data": truncated_data
                            }
                            output = json.dumps(warning_obj)
                        
                        logger.info(
                            f"Truncated output: {len(output_str)//1024}KB → {len(output)//1024}KB "
                            f"(final output {len(output)} bytes)"
                        )
                        
                        callback_result = {
                            "warning": f"Truncated ({len(output_str)//1024}KB → {len(output)//1024}KB)",
                            "partial_data": True
                        }
                    else:
                        output = output_str
                        callback_result = result
                    
                    # Record output in span
                    tool_span.set_output({
                        "size_bytes": len(output),
                        "truncated": len(output_str) > MAX_FINAL_OUTPUT_SIZE
                    })
                    
                    if event_callback:
                        await event_callback("tool_response", {
                            "tool": function_name,
                            "success": True,
                            "result": callback_result
                        })
                    
                except Exception as e:
                    logger.error(f"Tool execution failed: {e}")
                    output = json.dumps({"error": str(e)})
                    
                    if event_callback:
                        await event_callback("tool_response", {
                            "tool": function_name,
                            "success": False,
                            "error": str(e)
                        })
                
                tool_outputs.append({
                    "tool_call_id": tool_call.id,
                    "output": output
                })
        
        # Submit tool outputs
        await self.client.beta.threads.runs.submit_tool_outputs(
            thread_id=thread_id,
            run_id=run.id,
            tool_outputs=tool_outputs
        )
    
    async def cleanup(self):
        """Cleanup resources"""
        if self.assistant:
            try:
                await self.client.beta.assistants.delete(self.assistant.id)
                logger.info(f"Deleted assistant: {self.assistant.id}")
            except Exception as e:
                logger.error(f"Failed to delete assistant: {e}")


# Import asyncio at module level for sleep
import asyncio

