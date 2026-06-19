# Examples

Small, dependency-light scripts for exploring `roshan-fahm-mcp` locally. None of
them require credentials or network access (they only build the server and read
its static catalog).

## `inspect_server.py`

Prints the wrapped service, the registered MCP tools (with their parameters),
and the catalog mapping each tool to its Fahm API endpoint.

```bash
python examples/inspect_server.py
```

Expected output (abridged):

```
========================================================================
roshan-fahm-mcp 0.1.0
========================================================================

Service: Fahm (فهم)
  vendor: Roshan AI  <https://www.roshan-ai.ir>
  host:   https://fahm.roshan-ai.ir/api
  auth:   Username/password are exchanged for a token via POST /account/login/ ...

Registered tools (10):
  - fahm_classify
      params: ['document_urls', 'tags', 'instance']
      Classify Alefba documents into one of a supplied set of labels (tags).
  ...
```

## Trying tools for real

To actually call Fahm you need credentials. Configure the default instance and
run the server over stdio, then connect an MCP client:

```bash
export ROSHAN_FAHM_USERNAME=your-user
export ROSHAN_FAHM_PASSWORD=your-pass
python -m roshan_fahm_mcp                 # stdio transport
# or
python -m roshan_fahm_mcp --transport streamable-http --port 8000
```

See the project [README](../README.md) for the full configuration reference and
an MCP client config snippet.
