# Adding a custom MCP

Step-by-step guide for adding a new MCP to your Paperclip setup.

## TL;DR

```powershell
acme-paperclip add-mcp my_new_mcp
# Edit the two files it creates
acme-paperclip install
```

## What gets created

Running `acme-paperclip add-mcp <name>` creates two files:

```
C:\Users\<you>\.paperclip\
├── mcps\<name>.yaml                       # the YAML registry entry
└── custom-mcp\research\<name>.py          # the Python MCP server
```

## Step 1 — Write your tools (Python)

Open the generated `<name>.py`. It looks like:

```python
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("<name>")

@mcp.tool()
def hello(message: str) -> str:
    """A trivial example tool — replace me."""
    return f"hello: {message}"

if __name__ == "__main__":
    mcp.run(transport="stdio")
```

Replace the `hello` function with your real tools. Each tool is a Python
function decorated with `@mcp.tool()`. The docstring becomes the description
the AI sees.

Example — a CRM lookup tool:

```python
@mcp.tool()
def lookup_customer(customer_id: str) -> dict:
    """Look up a customer by ID. Returns name, plan, account status."""
    # call your internal API here
    return {"name": "Acme Co", "plan": "enterprise", "status": "active"}

@mcp.tool()
def create_ticket(customer_id: str, subject: str, body: str) -> str:
    """Create a support ticket for a customer. Returns ticket URL."""
    # call your ticketing API
    return f"https://support.acme.com/tickets/12345"
```

Use real Python — type hints, docstrings, error handling, anything.
Imports work normally; `pip install` whatever you need.

## Step 2 — Update the YAML

Open the generated `<name>.yaml`. It looks like:

```yaml
name: <name>
description: TODO describe what this MCP does.
transport: stdio
command: python
args:
  - "C:\\Users\\...\\custom-mcp\\research\\<name>.py"

tools:
  - name: hello
    description: A trivial example tool — replace me.
```

Update the `description:` and replace the `tools:` list with each function
you wrote. The `name:` of each tool must match the Python function name.

Example for the CRM MCP above:

```yaml
name: crm
description: Look up customers and create support tickets.
transport: stdio
command: python
args:
  - "C:\\Users\\<you>\\.paperclip\\custom-mcp\\research\\crm.py"

tools:
  - name: lookup_customer
    description: Look up a customer by ID.
  - name: create_ticket
    description: Create a support ticket.
```

## Step 3 — Re-apply

```powershell
acme-paperclip install
```

This re-applies every MCP (including your new one) to every detected CLI.
Now Claude, Codex, and Gemini all know about your MCP.

## Step 4 — Verify

```powershell
claude mcp list
```

Your MCP should appear in the list. Open a Claude session and ask:

```
> use the <name> MCP to lookup customer 12345
```

If it returns a result, you're done.

## Step 5 — Tell your agents about it

For a specific agent to use your MCP, edit their `TOOLS.md` in the agent's
`instructions/` folder. Add a section:

```markdown
## <name> MCP

You have access to a `<name>` MCP. Use it when you need to:
- lookup customer info (`lookup_customer(customer_id)`)
- create a support ticket (`create_ticket(customer_id, subject, body)`)
```

Without TOOLS.md, the MCP is wired up but the agent doesn't know it exists.
With TOOLS.md, the agent will use it when relevant.

## Hosted (HTTP) MCPs

If your MCP is hosted on a server (Notion's hosted MCP, your own internal
service, etc.), skip the Python file. Use this YAML shape:

```yaml
name: notion
description: Read/write Notion via Notion's hosted MCP.
transport: http
url: https://mcp.notion.com/mcp

tools:
  - name: search_pages
    description: Search Notion pages.
```

Run `acme-paperclip install` and it'll register the URL with each CLI.
(Most hosted MCPs need OAuth — do that step in each CLI separately.)

## Removing an MCP

Delete the YAML and the Python file, then re-run `acme-paperclip install`.
(Or manually edit `~/.claude.json` etc. to remove the entry.)
