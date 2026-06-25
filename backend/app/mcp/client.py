import os
import sys
import asyncio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from backend.app.config import settings

class MCPClientManager:
    def __init__(self):
        # Stdio parameters to execute the MCP Server script as a sub-process
        self.server_params = StdioServerParameters(
            command=settings.MCP_SERVER_COMMAND,
            args=[settings.MCP_SERVER_SCRIPT],
            env=os.environ.copy()  # Inject GEMINI_API_KEY into the sub-process
        )
        self.client_context = None
        self.read_stream = None
        self.write_stream = None
        self.session = None

    async def start(self):
        """Starts the MCP Server sub-process and initializes the JSON-RPC Client Session."""
        try:
            print(f"Starting MCP Server process: {settings.MCP_SERVER_COMMAND} {settings.MCP_SERVER_SCRIPT}...")
            self.client_context = stdio_client(self.server_params)
            
            # Enter the context manager to start the process and get streams
            self.read_stream, self.write_stream = await self.client_context.__aenter__()
            
            # Create Client Session over the stdio streams
            self.session = ClientSession(self.read_stream, self.write_stream)
            await self.session.__aenter__()
            
            # Initialize connection
            await self.session.initialize()
            print("MCP Client successfully connected and initialized.")
        except Exception as e:
            print(f"Failed to start MCP Server: {str(e)}", file=sys.stderr)
            raise e

    async def stop(self):
        """Terminates the session and cleans up the sub-process."""
        try:
            if self.session:
                await self.session.__aexit__(None, None, None)
                self.session = None
            if self.client_context:
                await self.client_context.__aexit__(None, None, None)
                self.client_context = None
            print("MCP Client successfully stopped.")
        except Exception as e:
            print(f"Error while stopping MCP client: {str(e)}", file=sys.stderr)

    async def list_tools(self):
        """Queries the server for all registered tools."""
        if not self.session:
            await self.start()
        result = await self.session.list_tools()
        return result.tools

    async def call_tool(self, tool_name: str, arguments: dict) -> str:
        """Invokes a tool on the MCP server and returns the text response."""
        if not self.session:
            await self.start()
        
        print(f"Calling MCP Tool: {tool_name} with arguments: {arguments}")
        result = await self.session.call_tool(tool_name, arguments)
        
        # Extract text content from MCP response format
        if hasattr(result, "content") and result.content:
            texts = [item.text for item in result.content if hasattr(item, "text")]
            return "\n".join(texts)
        
        return str(result)

# Global singleton client manager
mcp_client = MCPClientManager()
