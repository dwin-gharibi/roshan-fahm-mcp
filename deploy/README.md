# Deploying roshan-fahm-mcp

`roshan-fahm-mcp` is a small, stateless Python process (its only state is an
in-memory token cache per instance), so it is easy to run and scale. It speaks
MCP over `stdio` or, for networked deployments, over `streamable-http` / `sse`.

This directory contains three ways to deploy it to Kubernetes:

| Path           | Use it when                                                      |
| -------------- | --------------------------------------------------------------- |
| `helm/`        | You use Helm and want a configurable, reusable chart.           |
| `kubernetes/`  | You want plain manifests (kustomize) to read/apply directly.    |
| `terraform/`   | You manage infrastructure as code with Terraform.               |

All three render the same configuration model: non-secret values (base URLs,
`verify_ssl`, log level, default instance) go into a **ConfigMap**, and secrets
(tokens, usernames, passwords) go into a **Secret**. Both are mounted into the
container via `envFrom`.

> The container runs the **streamable-http** transport on port `8000` by
> default (see the image `CMD`). Point your MCP client at the Service / Ingress.

## Configuration model

Every setting is an environment variable (see the top-level README for the full
table). The important ones for a deployment:

- `ROSHAN_FAHM__DEFAULT_INSTANCE` — instance used when a tool omits `instance`.
- `ROSHAN_FAHM__INSTANCES__<NAME>__BASE_URL` — Fahm base URL for `<NAME>`.
- `ROSHAN_FAHM__INSTANCES__<NAME>__USERNAME` / `__PASSWORD` — login creds, **or**
- `ROSHAN_FAHM__INSTANCES__<NAME>__TOKEN` — a static token.
- `ROSHAN_FAHM__INSTANCES__<NAME>__VERIFY_SSL` — `false` for self-signed hosts.

Add as many `<NAME>` instances as you need; tools route to them via `instance`.

## Helm

```bash
helm install fahm ./deploy/helm/roshan-fahm-mcp \
  --set instances.default.username=$FAHM_USERNAME \
  --set instances.default.password=$FAHM_PASSWORD

# Multiple instances + ingress + autoscaling:
helm install fahm ./deploy/helm/roshan-fahm-mcp \
  --set instances.default.base_url=https://fahm.roshan-ai.ir/api \
  --set instances.default.username=$FAHM_USERNAME \
  --set instances.default.password=$FAHM_PASSWORD \
  --set instances.onprem.base_url=https://fahm.internal/api \
  --set instances.onprem.token=$ONPREM_TOKEN \
  --set instances.onprem.verify_ssl=false \
  --set ingress.enabled=true --set ingress.hosts[0].host=fahm-mcp.example.com \
  --set autoscaling.enabled=true
```

To use a pre-existing Secret instead of letting the chart create one, set
`--set existingSecret=my-secret`.

## Raw Kubernetes (kustomize)

```bash
cd deploy/kubernetes
cp secret.example.yaml secret.yaml   # then edit secret.yaml with real values
kubectl apply -k .
```

`secret.yaml` is intentionally not committed; only `secret.example.yaml` is.

## Terraform

```bash
cd deploy/terraform
terraform init
terraform apply \
  -var 'instances={ default = { base_url = "https://fahm.roshan-ai.ir/api", username = "u", password = "p" } }'
```

The `instances` variable is marked `sensitive`, so credentials are not printed
in plan/apply output.

## Scaling & high availability

- The process is stateless apart from a per-instance, in-memory token cache, so
  it scales horizontally: run multiple replicas behind the Service. Each replica
  logs in independently and re-logs-in automatically on `401`.
- Enable the HorizontalPodAutoscaler (`autoscaling.enabled=true` in Helm, or the
  `hpa.yaml` manifest) to scale on CPU.
- Liveness/readiness probes use a TCP check on the HTTP port. For a deeper
  check, call the `healthcheck` tool from your client (it hits Fahm's
  `GET /healthcheck`).

## Security notes

- Secrets only ever live in the Kubernetes Secret (or your existing Secret).
  Tokens/passwords are never logged and are redacted from error messages.
- The `list_instances` tool returns only names and base URLs — never secrets.
- Containers run as a non-root user with a read-only root filesystem and all
  Linux capabilities dropped.
