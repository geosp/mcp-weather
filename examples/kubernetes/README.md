# Kubernetes Weather Service Deployments

Deployment options for the Weather MCP Server in Kubernetes with K-Gateway integration.
The server runs MCP-only over HTTP (`mcp-weather --mode http --no-auth`) and is served without
authentication, so protection is handled by the gateway.

## Available Deployments

### 1. Ansible Playbook (RECOMMENDED)
**File:** `weather-mcp-mcp.yml`

**Purpose:** MCP deployment with a Dynamic Backend for proper MCP tool integration.

**Features:**
- ✅ StreamableHTTP transport (`--mode http --no-auth`, MCP endpoint at `/mcp`)
- ✅ Dynamic Backend with label selectors
- ✅ Proper "MCP Service" recognition in K-Gateway UI
- ✅ VS Code MCP extension / GitHub Copilot integration
- ✅ In-memory geocoding cache (Redis optional, see below)

**Usage:**
```bash
ansible-playbook weather-mcp-mcp.yml
ansible-playbook weather-mcp-mcp.yml -e test_endpoint=gateway  # Test via the gateway
```

`test_endpoint` options: `internal` (cluster service, default) or `gateway`.

**Test Integration:**
```bash
# Configure VS Code MCP (.vscode/mcp.json)
{
  "servers": {
    "weather-gateway": {
      "type": "http",
      "url": "http://agentgateway.mixwarecs-home.net/weather-mcp-dynamic/mcp"
    }
  }
}
```

### 2. Manual Manifest Deployment
**Directory:** `manifests/mcp-dynamic/`

**Purpose:** Direct kubectl deployment without Ansible. See [manifests/README.md](manifests/README.md).

```bash
kubectl apply -f manifests/mcp-dynamic/
```

## Cleanup

```bash
ansible-playbook cleanup-weather-mcp-mcp.yml
```

## Configuration

NWS defaults are `WEATHER_NWS_ALERTS_URL=https://api.weather.gov/alerts/active`,
`WEATHER_NWS_POINTS_URL=https://api.weather.gov/points`, and a package-version derived
`WEATHER_NWS_USER_AGENT` (`mcp-weather/0.5.0 (https://github.com/geosp/mcp-weather)`). Override
them in the container env only when needed. Alert lookups make up to three uncached upstream
requests (fresh geocoding + up to two `api.weather.gov` requests) and bypass the geocoding cache,
so pods need egress to `geocoding-api.open-meteo.com`, `api.open-meteo.com`, and
`api.weather.gov`. Pin `v0.5.0` for this release's four-tool contract.

Common variables (edit in `weather-mcp-mcp.yml`):

```yaml
ai_namespace: "ai-services"
kgateway_namespace: "kgateway-system"
weather_image: "ghcr.io/geosp/mcp-weather:master"
service_name: "weather-mcp-dynamic"
service_port: 3001
```

The gateway hostname (`agentgateway.mixwarecs-home.net`) is set inline in the playbook; change it
for your environment.

By default the geocoding cache is in memory, per pod. To share it in Redis instead, install the
extra and select the backend in the playbook's container spec:

```yaml
args: ["--from", "mcp-weather[redis] @ git+https://github.com/geosp/mcp-weather", "mcp-weather", "--mode", "http", "--no-auth", ...]
env:
  - name: WEATHER_CACHE_BACKEND
    value: "redis"
  - name: MCP_REDIS_HOST
    value: "redis.example.com"  # ← Your Redis host (no caching if unreachable)
```

## Architecture

```
GitHub Copilot ←→ VS Code MCP Extension ←→ HTTP ←→ K-Gateway (MCP Backend)
                                                       ↓ /weather-mcp-dynamic/*
                                                   Weather Service (MCP, --mode http --no-auth)
                                                           ↓ HTTP
                                                   Open-Meteo API + NWS API (api.weather.gov)
```

## Troubleshooting

### Check Deployment Status
```bash
kubectl get pods,svc -n ai-services -l app=weather-mcp-dynamic
kubectl get backend,httproute,trafficpolicy -n ai-services -l app=weather-mcp-dynamic
```

### Common Issues

**1. Backend not recognized as MCP type:**
```bash
kubectl describe backend weather-mcp-dynamic-backend -n ai-services
# Check: spec.type: MCP and selector labels match service
```

**2. Route not working:**
```bash
kubectl describe httproute weather-mcp-dynamic-route -n ai-services
# Check: parentRefs match gateway and hostnames are correct
```

**3. Authentication blocked at the gateway:**
```bash
kubectl get trafficpolicy weather-mcp-dynamic-no-auth -n ai-services -o yaml
# Verify: authConfig.disabled: true
```

**4. "Redis ... is unavailable: operating without caching" in the logs (Redis backend only):**
the server is working but not caching; check `MCP_REDIS_HOST` and Redis reachability.

### Logs
```bash
# Service logs
kubectl logs -n ai-services -l app=weather-mcp-dynamic -f

# K-Gateway logs
kubectl logs -n kgateway-system -l app=kgateway -f
```

## Development

### Local Testing
```bash
# Port forward for direct access
kubectl port-forward -n ai-services svc/weather-mcp-dynamic 3001:3001

# Test with the MCP client
./test-mcp.sh --url http://localhost:3001/mcp
```

### Image Development
```bash
docker build -t ghcr.io/geosp/mcp-weather:dev .
docker push ghcr.io/geosp/mcp-weather:dev
# Then edit weather_image in the playbook
```

## Best Practices

1. **Pin a release** (image tag and git reference) instead of `master`
2. **Set resource limits** appropriate for your cluster
3. **Use HTTPS** in production (configure TLS in K-Gateway)
4. **Keep gateway authentication disabled** only for public tool routes
5. **Use network policies** to limit pod-to-pod communication
6. **Start with 2 replicas** for high availability; use an HPA to scale
