"""
API Server that wraps A2A Agent Client functionality.
This server exposes REST endpoints to interact with A2A agents.
"""

import logging
from typing import Any, Optional
from uuid import uuid4

import httpx
import uvicorn
from fastapi import FastAPI, HTTPException, Header
from pydantic import BaseModel, Field
import json

from a2a.client import A2ACardResolver, A2AClient
from a2a.types import (
    AgentCard,
    MessageSendParams,
    SendMessageRequest,
)
from a2a.utils.constants import EXTENDED_AGENT_CARD_PATH

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# Request/Response Models
class SendMessageRequestBody(BaseModel):
    """Request body for sending messages"""
    auth: str = Field(
        description="token for Provider EDC"
    )
    provider_edc_endpoint: str = Field(
        description="endpoint for Provider EDC"
    )
    agent_card_without_url: str = Field(
        description="agent card json string without url"
    )
    message: str = Field(
        description="send message to AI Service"
    )

class AgentCardRequestBody(BaseModel):
    """Request body for fetching agent card"""
    agent_base_url: str = Field(
        default="http://localhost:9999",
        description="Base URL of the A2A agent"
    )
    use_extended_card: bool = Field(
        default=False,
        description="Whether to fetch authenticated extended card"
    )


class A2AAPIServer:
    """API Server for A2A Agent interactions"""

    def __init__(self):
        self.app = FastAPI(
            title="A2A Agent API Server",
            description="REST API wrapper for A2A Agent Client",
            version="1.0.0"
        )
        self._setup_routes()

    def _setup_routes(self):
        """Setup API routes"""

        @self.app.get("/")
        async def root():
            """Health check endpoint"""
            return {
                "status": "running",
                "service": "A2A Agent API Server"
            }

        @self.app.post("/agent/card")
        async def get_agent_card(
            request: AgentCardRequestBody,
            authorization: Optional[str] = Header(None)
        ):
            """
            Fetch agent card from the A2A agent.
            
            Args:
                request: Request body with agent base URL and card type
                authorization: Optional authorization header for extended card
            
            Returns:
                Agent card JSON
            """
            try:
                async with httpx.AsyncClient() as httpx_client:
                    resolver = A2ACardResolver(
                        httpx_client=httpx_client,
                        base_url=request.agent_base_url,
                    )

                    # Fetch public card first
                    public_card = await resolver.get_agent_card()

                    # If extended card is requested and supported
                    if request.use_extended_card and public_card.supports_authenticated_extended_card:
                        if not authorization:
                            raise HTTPException(
                                status_code=401,
                                detail="Authorization header required for extended card"
                            )

                        headers = {"Authorization": authorization}
                        extended_card = await resolver.get_agent_card(
                            relative_card_path=EXTENDED_AGENT_CARD_PATH,
                            http_kwargs={"headers": headers}
                        )
                        return extended_card.model_dump(exclude_none=True)

                    return public_card.model_dump(exclude_none=True)

            except Exception as e:
                logger.error(f"Error fetching agent card: {e}", exc_info=True)
                raise HTTPException(status_code=500, detail=str(e))

        @self.app.post("/agent/message")
        async def send_message(request: SendMessageRequestBody):
            """
            Send a message to the A2A agent and get a response.
            
            Args:
                request: Request body with message and agent details
            
            Returns:
                Agent response JSON
            """
            logger.info("Received /agent/message request")
            headers = {'Authorization': request.auth}
            try:
                async with httpx.AsyncClient(headers=headers) as httpx_client:
                    # AgentCardを生成
                    agent_card = json.loads(request.agent_card_without_url)
                    agent_card['url'] = request.provider_edc_endpoint
                    agent_card_json_str = json.dumps(agent_card)
                    public_card = AgentCard.model_validate_json(agent_card_json_str)

                    # Initialize client
                    client = A2AClient(
                        httpx_client=httpx_client,
                        agent_card=public_card
                    )

                    # Prepare message
                    message_id = uuid4().hex
                    send_message_payload: dict[str, Any] = {
                        'message': {
                            'role': 'user',
                            'parts': [
                                {'kind': 'text', 'text': request.message}
                            ],
                            'messageId': message_id,
                        },
                    }

                    # Send message
                    request_id = str(uuid4())
                    send_request = SendMessageRequest(
                        id=request_id,
                        params=MessageSendParams(**send_message_payload)
                    )
                    
                    response = await client.send_message(send_request, http_kwargs={"headers": headers})
                    logger.info("Message sent successfully")

                    return response.model_dump(mode="json", exclude_none=True)

            except Exception as e:
                logger.error(f"Error in /agent/message: {type(e).__name__}: {e}", exc_info=True)
                raise HTTPException(status_code=500, detail=str(e))

    def run(self, host: str = "0.0.0.0", port: int = 8000):
        """
        Run the API server.
        
        Args:
            host: Host to bind to
            port: Port to bind to
        """
        logger.info(f"Starting A2A API Server on {host}:{port}")
        uvicorn.run(self.app, host=host, port=port)

def main():
    """Main entry point"""
    server = A2AAPIServer()
    server.run(host="0.0.0.0", port=8000)


if __name__ == "__main__":
    main()
