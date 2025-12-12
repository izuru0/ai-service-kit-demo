code # Hello World A2A Agent

This is a Hello World example agent that demonstrates the Agent-to-Agent (A2A) protocol.
It includes both an **Provider Agent Server** (port 9999) and an **Consumer Client Server** (port 8000).

## Components

- **Provider Agent Server** (`__main__.py`) - A2A protocol agent that returns "Hello World" messages
- **Consumer Client Server** (`api_server.py`) - REST API wrapper for EDC-mediated A2A agent interactions
- **Agent Executor** (`agent_executor.py`) - Core provider agent logic implementation

## Architecture

```
Client (Postman/curl)
    ↓ HTTP POST with EDR token
Consumer Client Server (port 8000)
    ↓ A2A JSON-RPC over HTTP
Provider EDC Data Plane
    ↓ Proxied request
Provider Agent Server (port 9999)
    ↓ Response
Client
```

## Local Development

### 1. Start the Agent Server

```bash
cd ~/tutorial-resources/a2a
uv run .
```

The agent will start on `http://localhost:9999`

### 2. Start the API Server (Optional)

```bash
cd ~/tutorial-resources/a2a
uv run api_server.py
```

The Consumer Client Server will start on `http://localhost:8000`

### 3. Test Direct Connection (without EDC)

```bash
# Test Agent Card retrieval
curl http://localhost:9999/.well-known/agent-card.json | jq .

# Test message sending directly
curl -X POST http://localhost:8000/agent/message \
  -H "Content-Type: application/json" \
  -d '{
    "auth": "",
    "provider_edc_endpoint": "http://localhost:9999",
    "agent_card_without_url": "{\"name\":\"Hello World Agent\",\"description\":\"Just a hello world agent\",\"version\":\"1.0.0\",\"defaultInputModes\":[\"text\"],\"defaultOutputModes\":[\"text\"],\"capabilities\":{\"streaming\":false},\"skills\":[{\"id\":\"hello_world\",\"name\":\"Returns hello world\",\"description\":\"just returns hello world\",\"tags\":[\"hello world\"],\"examples\":[\"hi\",\"hello world\"]}],\"supportsAuthenticatedExtendedCard\":false}",
    "message": "Hello!"
  }' | jq .
```

## Build Container Images

### Build Agent Server Image

```bash
cd ~/tutorial-resources/a2a
docker build -f Dockerfile.agent -t helloworld-agent:latest .
```

### Build API Server Image

```bash
cd ~/tutorial-resources/a2a
docker build -f Dockerfile.api -t helloworld-api:latest .
```

> [!TIP]  
> You can use `podman` instead of `docker` for these commands.

## Deploy to Kubernetes (MXD)

### Prerequisites

- MXD environment running (Alice and Bob EDC deployed)
- KinD cluster named `mxd`
- Terraform installed

### Deployment Steps

#### 1. Load Images to KinD Cluster

```bash
kind load docker-image --name mxd helloworld-agent:latest
kind load docker-image --name mxd helloworld-api:latest
```

#### 2. Copy Terraform Configuration

```bash
cp ~/tutorial-resources/a2a/helloworld.tf ~/tutorial-resources/mxd/
```

#### 3. Deploy with Terraform

```bash
cd ~/tutorial-resources/mxd
terraform init  # First time only
terraform apply
```

#### 4. Verify Deployment

```bash
kubectl get pods -n mxd | grep helloworld
kubectl get svc -n mxd | grep helloworld
```

### Test Deployment

#### Test Agent Server Directly

```bash
kubectl run -n mxd test-pod --image=curlimages/curl --rm -i --restart=Never -- \
  curl -s http://helloworld-agent:9999/.well-known/agent-card.json
```

#### Test via EDC (with port-forward)

```bash
# 1. Start port forwarding
kubectl port-forward -n mxd svc/helloworld-api 8000:8000 --address 0.0.0.0 &

# 2. Get EDR token (follow MXD EDC workflow)
# - Catalog Request
# - Contract Negotiation
# - Transfer Process
# - Get EDR Token

# 3. Send message through EDC
curl -X POST http://localhost:8000/agent/message \
  -H "Content-Type: application/json" \
  -d '{
    "auth": "<EDR_TOKEN>",
    "provider_edc_endpoint": "http://alice-tractusx-connector-dataplane:8081/api/public",
    "agent_card_without_url": "{\"name\":\"Hello World Agent\",\"description\":\"Just a hello world agent\",\"version\":\"1.0.0\",\"defaultInputModes\":[\"text\"],\"defaultOutputModes\":[\"text\"],\"capabilities\":{\"streaming\":false},\"skills\":[{\"id\":\"hello_world\",\"name\":\"Returns hello world\",\"description\":\"just returns hello world\",\"tags\":[\"hello world\"],\"examples\":[\"hi\",\"hello world\"]}],\"supportsAuthenticatedExtendedCard\":false}",
    "message": "Hello from EDC!"
  }' | jq .

# 4. Stop port forwarding
killall kubectl
```

## Update Deployment

When you make changes to the code:

```bash
# 1. Rebuild images
cd ~/tutorial-resources/a2a
docker build -f Dockerfile.agent -t helloworld-agent:latest .
docker build -f Dockerfile.api -t helloworld-api:latest .

# 2. Reload to KinD
kind load docker-image --name mxd helloworld-agent:latest
kind load docker-image --name mxd helloworld-api:latest

# 3. Restart deployments (faster than terraform apply)
kubectl rollout restart deployment -n mxd helloworld-agent
kubectl rollout restart deployment -n mxd helloworld-api

# 4. Wait for rollout to complete
kubectl rollout status deployment -n mxd helloworld-agent
kubectl rollout status deployment -n mxd helloworld-api
```

Alternatively, use Terraform:

```bash
cd ~/tutorial-resources/mxd
terraform apply
```

## API Endpoints

### Consumer Client Server (port 8000)

- `GET /` - Health check
- `POST /agent/card` - Get agent card
- `POST /agent/message` - Send message to agent through EDC

**Request Body for `/agent/message`**:
```json
{
  "auth": "string (EDR token)",
  "provider_edc_endpoint": "string (Provider EDC endpoint)",
  "agent_card_without_url": "string (Agent card JSON without url field)",
  "message": "string (Message to send)"
}
```

See [API_SERVER_README.md](API_SERVER_README.md) for detailed API documentation.

### Provider Agent Server (port 9999)

- `GET /.well-known/agent-card.json` - Get agent card
- `POST /` - JSON-RPC endpoint for A2A protocol

## Files

- `agent_executor.py` - Agent logic implementation
- `api_server.py` - REST API server for EDC integration
- `__main__.py` - Agent server entry point
- `__init__.py` - Python package initialization
- `Dockerfile.agent` - Container image for agent server
- `Dockerfile.api` - Container image for API server
- `requirements.txt` - Python dependencies
- `pyproject.toml` - Python project configuration
- `helloworld.tf` - Terraform configuration for Kubernetes deployment

## Troubleshooting

### Check Logs

```bash
# Agent logs
kubectl logs -n mxd deployment/helloworld-agent --tail=100

# API logs
kubectl logs -n mxd deployment/helloworld-api --tail=100

# Follow logs in real-time
kubectl logs -n mxd deployment/helloworld-api -f
```

### Common Issues

**405 Method Not Allowed**: Agent receives wrong HTTP method (should be POST)
- Check EDC Asset configuration for `edc:method` property

**400 Bad Request**: Request body validation failed
- Verify `agent_card_without_url` is valid JSON with array fields
- Ensure `defaultInputModes`, `defaultOutputModes`, and `skills` are arrays

**401 Unauthorized**: EDR token invalid or expired
- Regenerate EDR token through EDC workflow

**500 Server Error**: EDC proxy configuration issue
- Check EDC Asset has `edc:proxyBody: "true"`
- Verify `transferType: "HttpData-PULL"` in Transfer Process

## Disclaimer

Important: The sample code provided is for demonstration purposes and illustrates the mechanics of the Agent-to-Agent (A2A) protocol. When building production applications, it is critical to treat any agent operating outside of your direct control as a potentially untrusted entity.

All data received from an external agent—including but not limited to its AgentCard, messages, artifacts, and task statuses—should be handled as untrusted input. For example, a malicious agent could provide an AgentCard containing crafted data in its fields (e.g., description, name, skills.description). If this data is used without sanitization to construct prompts for a Large Language Model (LLM), it could expose your application to prompt injection attacks. Failure to properly validate and sanitize this data before use can introduce security vulnerabilities into your application.
