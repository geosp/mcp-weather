# MCP Weather Deployment Examples

This directory contains examples for deploying the Weather MCP Server.

## Available Examples

### Kubernetes Deployment (`kubernetes/`)

Deployment behind K-Gateway (agentgateway) using a Dynamic MCP Backend, either with Ansible or
with plain manifests. See [kubernetes/README.md](kubernetes/README.md).

#### 1. Ansible Playbook - **RECOMMENDED**
**File:** `kubernetes/weather-mcp-mcp.yml` (cleanup: `kubernetes/cleanup-weather-mcp-mcp.yml`)

**Features:**
- ✅ Pure MCP protocol with StreamableHTTP transport (`mcp-weather --mode http --no-auth`)
- ✅ Dynamic Backend with label selectors for auto-discovery
- ✅ Proper MCP transport type recognition in K-Gateway UI
- ✅ Built-in MCP connectivity test (internal or via gateway)

**Architecture:**
```
GitHub Copilot ←→ VS Code MCP ←→ HTTP ←→ K-Gateway ←→ Weather Service (MCP)
                                          ↓ /weather-mcp-dynamic/*        ↓
                                                       Open-Meteo API + NWS API (api.weather.gov)
```

**Quick Start:**
```bash
cd examples/kubernetes
ansible-playbook weather-mcp-mcp.yml
```

#### 2. Manual Manifest Deployment
**Directory:** `kubernetes/manifests/mcp-dynamic/`

Direct kubectl deployment without Ansible for simple setups and GitOps.

### Prerequisites

- Kubernetes cluster with K-Gateway installed
- Ansible with `kubernetes.core` collection (playbook only)
- kubectl configured with cluster access
- Existing `agentgateway` Gateway resource in the `kgateway-system` namespace

## Configuration Variables

Key variables to customize in the playbook:

```yaml
# Cluster Configuration
kubeconfig_path: "{{ playbook_dir }}/../../../kubeconfig"
ai_namespace: "ai-services"
kgateway_namespace: "kgateway-system"

# Container Image
weather_image: "ghcr.io/geosp/mcp-weather:master"
service_name: "weather-mcp-dynamic"
service_port: 3001
```

The container runs `uvx --from git+https://github.com/geosp/mcp-weather mcp-weather --mode http --no-auth ...`,
so the code is loaded from GitHub at startup: change the git reference to deploy a different
version without rebuilding the image (for example pin `@v0.5.0`).

NWS settings are optional and default to the public endpoints; set these in the container
environment only to override them:

```yaml
env:
  - name: WEATHER_NWS_ALERTS_URL
    value: "https://api.weather.gov/alerts/active"
  - name: WEATHER_NWS_POINTS_URL
    value: "https://api.weather.gov/points"
  - name: WEATHER_NWS_USER_AGENT
    value: "mcp-weather/0.5.0 (https://github.com/geosp/mcp-weather)"
```

The default `WEATHER_NWS_USER_AGENT` derives from the package version if unset. Forecast tools
call `geocoding-api.open-meteo.com` and `api.open-meteo.com`; alert calls bypass the geocoding
cache, are never cached, and make up to three uncached upstream requests (fresh geocoding plus up
to two `api.weather.gov` requests). Allow egress to both Open-Meteo and `api.weather.gov` in
network policies.

By default the geocoding cache is in memory, per pod. To share it in Redis instead, install the
extra and select the backend in the container spec:

```yaml
args: ["--from", "mcp-weather[redis] @ git+https://github.com/geosp/mcp-weather", "mcp-weather", "--mode", "http", "--no-auth", ...]
env:
  - name: WEATHER_CACHE_BACKEND
    value: "redis"
  - name: MCP_REDIS_HOST
    value: "redis.example.com"  # ← Your Redis host (no caching if unreachable)
```

### Environment-Specific Customization

**Development:** single replica, reduced resource limits, `--log-level DEBUG`

**Production:** pin a release (git tag) instead of `master`, increase resource requests/limits,
add monitoring and alerting

## Testing Deployments

```bash
# Playbook: test via cluster service (default) or via the gateway
ansible-playbook weather-mcp-mcp.yml -e test_endpoint=internal
ansible-playbook weather-mcp-mcp.yml -e test_endpoint=gateway

# From your machine, with the MCP test client
./test-mcp.sh --url http://agentgateway.mixwarecs-home.net/weather-mcp-dynamic/mcp "Tokyo"
```

### VS Code Integration

1. **Update MCP configuration** (`.vscode/mcp.json`):
   ```json
   {
     "servers": {
       "weather-gateway": {
         "type": "http",
         "url": "http://agentgateway.mixwarecs-home.net/weather-mcp-dynamic/mcp"
       }
     }
   }
   ```

2. **Test in GitHub Copilot:**
   ```
   "What's the weather in Tokyo?"
   "Get weather forecast for Madrid"
   ```

3. **Verify in K-Gateway UI:** the "MCP Services" section should list `weather-mcp-dynamic`
   as an MCP Service.

## Troubleshooting

**1. Route not accepted:**
```bash
kubectl get httproute weather-mcp-dynamic-route -n ai-services -o yaml
# Check status.parents[].conditions for acceptance
```

**2. Backend not recognized as MCP type / service discovery issues:**
```bash
kubectl describe backend weather-mcp-dynamic-backend -n ai-services
kubectl get service weather-mcp-dynamic -n ai-services
# Check spec.type: MCP and that the label selectors match the service labels
```

**3. Gateway still requires authentication:**
```bash
kubectl get trafficpolicy -n ai-services -l app=weather-mcp-dynamic -o yaml
# Verify authConfig.disabled: true
```

**4. Service not ready:**
```bash
kubectl get pods -n ai-services -l app=weather-mcp-dynamic
kubectl logs -n ai-services -l app=weather-mcp-dynamic
```

## Cleanup

```bash
# Ansible deployment
ansible-playbook cleanup-weather-mcp-mcp.yml

# Manual manifests
kubectl delete -f manifests/mcp-dynamic/
```

## Security Considerations

The server serves HTTP **without authentication**. Access control belongs at the gateway or
network level. These examples additionally disable gateway authentication for the weather route
(TrafficPolicy with `authConfig.disabled: true`), because weather data is public and it
simplifies client integration. Only the weather route is affected:

```mermaid
flowchart TB
    subgraph A["🔒 Authenticated Routes"]
        X["/api/*"]
        Y["/admin/*"]
        noteA["← Normal K-Gateway authentication"]
    end

    subgraph B["🌐 Public Tool Routes"]
        W["/weather-mcp-dynamic/*"]
        Z["/other-tool-service/*"]
        noteB["← Authentication bypassed"]
    end

    A --> B
```

If you need the gateway to authenticate callers, remove that TrafficPolicy. If you need the
server itself to authenticate, see the `create_auth_provider()` hook in
[mcp-service-kit](https://github.com/geosp/mcp-service-kit).

For production deployments, also consider network policies, resource quotas, pod security
standards and TLS at the gateway.
