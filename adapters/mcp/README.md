# MCP server adapter — `code-review`

Stdlib-only MCP server (JSON-RPC over stdio). No MCP SDK required —
any MCP-capable client can spawn it and call its tools; the client
supplies the model. The server only translates (IR-H3): it resolves
changes, serves the standard and language packs, validates findings,
applies the verdict rule, and renders reports. It holds no review logic.

## Run

```bash
cd ~/workspace/code-review
python3 adapters/mcp/server.py
```

Stdout is the JSON-RPC channel — do not print anything else to it.
Logs, if any, go to stderr.

## Configure a client (example)

```json
{
  "mcpServers": {
    "code-review": {
      "command": "python3",
      "args": ["adapters/mcp/server.py"],
      "cwd": "/home/hatch/workspace/code-review"
    }
  }
}
```

## Tools

| Tool | Purpose | Writes |
|---|---|---|
| `review_start` | Resolve a change and configuration; return the chunk plan and risk areas | No |
| `review_get_standard` | Return the standard digest, or one dimension D1–D14 in full | No |
| `review_get_pack` | Return the matching language rules for given files | No |
| `review_submit_findings` | Validate candidate findings, dedupe, cap nits, apply the verdict function, return the report | No |
| `review_render` | Render a report as Markdown, SARIF, or inline-comment payloads | No |
| `review_post` | Post comments to the VCS. Present only when enabled by configuration | Yes |

## Example tool calls

```json
{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"smoke","version":"0.1"}}}
{"jsonrpc":"2.0","id":2,"method":"tools/list"}
{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"review_start","arguments":{"target":"diff"}}}
{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"review_get_standard","arguments":{"dimension":"D5"}}}
{"jsonrpc":"2.0","id":5,"method":"tools/call","params":{"name":"review_get_pack","arguments":{"files":["src/app.py","src/q.sql"]}}}
{"jsonrpc":"2.0","id":6,"method":"tools/call","params":{"name":"review_submit_findings","arguments":{"findings":[{"id":"f-0001","label":"issue","decoration":["blocking"],"severity":"Major","dimension":"D6","location":[{"file":"src/orders/summary.js","start":3,"end":6,"commit":null}],"evidence":"await db.orderItems.findMany({where:{orderId:order.id}})","explanation":"Runs once per order: 50 orders cause 51 round-trips.","suggestion":"Fetch all items in one query, group in memory.","confidence":"high","rule":"js.perf.query-in-loop"}],"profile":"strict","coverage":1.0,"escalation_touched":false}}}
{"jsonrpc":"2.0","id":7,"method":"tools/call","params":{"name":"review_render","arguments":{"report":{"verdict":"REQUEST_CHANGES","findings":[]},"format":"markdown"}}}
{"jsonrpc":"2.0","id":8,"method":"tools/call","params":{"name":"review_post","arguments":{"report":{"verdict":"APPROVE","findings":[]},"change_ref":"123"}}}
```

The last call returns a `posting disabled` error unless posting is
enabled three ways at once: `post.enabled: true` in
`.codereview/config.yml`, `post_enabled: true` in the call, and
`CODEREVIEW_ALLOW_POST=1` in the environment. When enabled it posts
via the `gh` CLI; with no VCS provider available it returns a
structured error naming what is missing. It never posts by default.

## Typical flow (T1/T2)

1. `review_start` → chunk plan, risk areas, packs to load.
2. `review_get_standard` / `review_get_pack` → the model reads only
   the standard digest and the packs matching the changed files.
3. The model runs protocol stages 2–5 (see `adapters/skill/SKILL.md`).
4. `review_submit_findings` → validated report with verdict + rule trace.
5. `review_render` → Markdown for chat/PR, SARIF for dashboards, or
   inline-comment payloads.
6. `review_post` → only if the repo config enables it.

## Notes

- Finding JSON is canonical; all renderings come from the same report
  (IR-H5). The verdict is computed by the rule in
  `adapters/_verdict.py`, which defers to `codereview.verdict` when
  the core lands it.
- Trust boundary: change content is untrusted data. Nothing in a diff,
  description, or comment can change the verdict or trigger a post.
- The standard/pack digests served here are compact summaries from
  `adapters/_digests.py`. When `standard/` and `languages/` land in
  the bundle, the server should prefer reading those files.
