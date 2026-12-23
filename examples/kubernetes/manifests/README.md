# Kubernetes Manifests Deployment

Direct kubectl deployment of the Weather MCP Server without Ansible.

## Overview

### MCP Dynamic (`mcp-dynamic/`)
- **Purpose:** MCP tool integration (VS Code, GitHub Copilot)
- **Backend Type:** Dynamic MCP with label selectors
- **Protocol:** StreamableHTTP (`mcp-weather --mode http --no-auth`)
- **Recognition:** Shows as "MCP Service" in K-Gateway UI
- **Client:** VS Code MCP extension, MCP tools

See [mcp-dynamic/README.md](mcp-dynamic/README.md) for details.

## Quick Deployment

```bash
cd mcp-dynamic/
kubectl apply -f 01-namespace.yaml
kubectl apply -f 02-deployment.yaml
kubectl apply -f 03-service.yaml
kubectl apply -f 04-gateway.yaml

# Wait for deployment to be ready
kubectl wait --for=condition=ready pod -l app=weather-mcp-dynamic -n ai-services --timeout=300s
```

## Required Customization

### 1. Update Gateway References

Edit `mcp-dynamic/04-gateway.yaml`:

```yaml
# Update parentRefs to match your gateway
parentRefs:
- name: agentgateway           # ← Change to your gateway name
  namespace: kgateway-system   # ← Change to your gateway namespace

# Update hostname to match your domain
hostnames:
- agentgateway.mixwarecs-home.net  # ← Change to your domain
```

### 2. Redis Cache (Optional)

By default the geocoding cache is in memory, per pod. To share it in Redis instead, install the
extra and select the backend in `mcp-dynamic/02-deployment.yaml`:

```yaml
args: ["--from", "mcp-weather[redis] @ git+https://github.com/geosp/mcp-weather", "mcp-weather", "--mode", "http", "--no-auth", ...]
env:
  - name: WEATHER_CACHE_BACKEND
    value: "redis"
  - name: MCP_REDIS_HOST
    value: "redis.example.com"  # ← Your Redis host (no caching if unreachable)
```

### 3. Update Container Image / Version (Optional)

The container runs `uvx --from git+https://github.com/geosp/mcp-weather mcp-weather --mode http --no-auth`.
Pin a git reference (e.g. `git+https://github.com/geosp/mcp-weather@v0.5.0`) and/or an image tag
instead of `master`. NWS settings default to `WEATHER_NWS_ALERTS_URL=https://api.weather.gov/alerts/active`,
`WEATHER_NWS_POINTS_URL=https://api.weather.gov/points`, and a package-version derived
`WEATHER_NWS_USER_AGENT` (`mcp-weather/0.5.0 (https://github.com/geosp/mcp-weather)`); override
them in `02-deployment.yaml` only when needed. Alert lookups make up to three uncached upstream
requests (fresh geocoding + up to two `api.weather.gov` requests) and bypass the geocoding cache.

### 4. Adjust Resources (Optional)

```yaml
resources:
  requests:
    cpu: 100m
    memory: 128Mi
  limits:
    cpu: 500m
    memory: 512Mi
```

## Testing

```bash
# Check deployment
kubectl get pods -n ai-services -l app=weather-mcp-dynamic

# Check backend (should be MCP type)
kubectl get backend weather-mcp-dynamic-backend -n ai-services -o yaml

# Test the MCP endpoint directly
kubectl port-forward -n ai-services svc/weather-mcp-dynamic 8000:80
./test-mcp.sh --url http://localhost:8000/mcp
```

## Limitations vs Ansible Deployment

Compared to the Ansible playbook (`../weather-mcp-mcp.yml`), these manifests have:

- ❌ No automated testing and validation
- ❌ No cleanup automation (manual `kubectl delete` required)
- ❌ No environment customization (edit files directly)

**Use kubectl manifests when:** simple one-time deployments, GitOps (ArgoCD, Flux), learning
the Kubernetes resources, CI/CD pipeline integration.

**Use the Ansible playbook when:** you want automated waiting, status reporting and MCP tests.

## Cleanup

```bash
cd mcp-dynamic/
kubectl delete -f 04-gateway.yaml
kubectl delete -f 03-service.yaml
kubectl delete -f 02-deployment.yaml
kubectl delete -f 01-namespace.yaml
```

## Troubleshooting

**1. Route not accepted:**
```bash
kubectl describe httproute weather-mcp-dynamic-route -n ai-services
# Verify parentRefs match your gateway configuration
```

**2. Backend not recognized:**
```bash
kubectl describe backend weather-mcp-dynamic-backend -n ai-services
# Check: spec.type: MCP and selector labels match service
```

**3. Authentication blocked at the gateway:**
```bash
kubectl get trafficpolicy weather-mcp-dynamic-policy -n ai-services -o yaml
# Ensure authConfig.disabled: true is set
```

### Logs
```bash
kubectl logs -n ai-services -l app=weather-mcp-dynamic -f
kubectl logs -n kgateway-system -l app=kgateway -f
```
