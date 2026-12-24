# MCP Dynamic Manifests

Kubernetes manifests for deploying Weather MCP Server with Dynamic Backend for proper MCP tool integration.

## Features

- ✅ **MCP-only server** over HTTP (`mcp-weather --mode http --no-auth`)
- ✅ **Dynamic Backend** with label selectors for auto-discovery
- ✅ **StreamableHTTP** transport protocol
- ✅ **MCP Service recognition** in K-Gateway UI
- ✅ **VS Code MCP extension** integration
- ✅ **GitHub Copilot** tool support

## Quick Deployment

```bash
# Apply manifests in order
kubectl apply -f 01-namespace.yaml
kubectl apply -f 02-deployment.yaml
kubectl apply -f 03-service.yaml
kubectl apply -f 04-gateway.yaml

# Wait for deployment
kubectl wait --for=condition=ready pod -l app=weather-mcp-dynamic -n ai-services --timeout=300s
```

## Customization Required

### 1. Gateway Configuration

Edit `04-gateway.yaml`:

```yaml
# Update parentRefs to match your gateway
parentRefs:
- name: agentgateway           # ← Your gateway name
  namespace: kgateway-system   # ← Your gateway namespace

# Update hostname to match your domain
hostnames:
- agentgateway.mixwarecs-home.net  # ← Your domain
```

### 2. Redis Cache (Optional)

By default the geocoding cache is in memory, per pod. To share it in Redis instead, install the
extra and select the backend in `02-deployment.yaml`:

```yaml
args: ["--from", "mcp-weather[redis] @ git+https://github.com/geosp/mcp-weather", "mcp-weather", "--mode", "http", "--no-auth", ...]
env:
  - name: WEATHER_CACHE_BACKEND
    value: "redis"
  - name: MCP_REDIS_HOST
    value: "redis.example.com"  # ← Your Redis host (no caching if unreachable)
```

### 3. Version (Optional)

Edit `02-deployment.yaml` to pin a git reference in the `uvx --from` argument, e.g.
`git+https://github.com/geosp/mcp-weather@v0.5.0`.

NWS settings default to `WEATHER_NWS_ALERTS_URL=https://api.weather.gov/alerts/active`,
`WEATHER_NWS_POINTS_URL=https://api.weather.gov/points`, and a package-version derived
`WEATHER_NWS_USER_AGENT` (`mcp-weather/0.5.0 (https://github.com/geosp/mcp-weather)`). Override
them in the deployment env only when needed; alert lookups make up to three uncached upstream
requests (fresh geocoding + up to two `api.weather.gov` requests) and need egress to
`geocoding-api.open-meteo.com`, `api.open-meteo.com`, and `api.weather.gov`.

## Testing

```bash
# Check deployment
kubectl get pods -n ai-services -l app=weather-mcp-dynamic

# Check backend (should show as MCP type)
kubectl get backend weather-mcp-dynamic-backend -n ai-services -o yaml

# Test the MCP endpoint directly
kubectl port-forward -n ai-services svc/weather-mcp-dynamic 8000:80
./test-mcp.sh --url http://localhost:8000/mcp
```

## VS Code Integration

Add to `.vscode/mcp.json`:

```json
{
  "servers": {
    "weather-dynamic-http": {
      "type": "http",
      "url": "http://agentgateway.mixwarecs-home.net/weather-mcp-dynamic/mcp"
    }
  }
}
```

## Architecture

```
GitHub Copilot ←→ VS Code MCP ←→ HTTP ←→ K-Gateway (MCP Backend)
                                          ↓ /weather-mcp-dynamic/*
                                      Weather Service (MCP, --mode http --no-auth)
                                          ↓
                          Open-Meteo API + NWS API (api.weather.gov)
```

The server itself has no authentication; `04-gateway.yaml` includes a TrafficPolicy that
disables gateway authentication for this route. Remove it if callers must authenticate.

## Cleanup

```bash
kubectl delete -f 04-gateway.yaml
kubectl delete -f 03-service.yaml
kubectl delete -f 02-deployment.yaml
kubectl delete -f 01-namespace.yaml
```
