# Testing Zomato MCP in VS Code

Start with the [standalone demo](../README.md). Python works without a remote account. This guide documents an optional test setup for users with permission.

**Provider restrictions.** [Zomato’s official manifest](https://github.com/Zomato/mcp-server-manifest#disclaimer) describes the server as testing-only and currently disallows third-party apps built on it. Contact Zomato about integration approval before connecting FoodOpt. The MIT licence grants no rights to Zomato services. Do not deploy a proxy service, automate checkout or bypass provider controls. If you lack permission, use the standalone demo.

## 1. Check your tools

Use a local [VS Code](https://code.visualstudio.com/) window with GitHub Copilot signed in and Agent chat available. Install [Python](https://www.python.org/downloads/) and [Node.js LTS](https://nodejs.org/en/download) including npm for the optional bridge. Restart VS Code after installation.

```powershell
python --version
node --version
npm.cmd --version
npx.cmd --version
```

Use py on Windows if python is missing. On macOS or Linux use python3, npm and npx. Open the repository root containing foodopt.py. Read the [prompt](../.github/prompts/zomato-optimizer.prompt.md) before using it.

## 2. Choose one connection method

In the Command Palette (Ctrl+Shift+P or Cmd+Shift+P), run **MCP: Add Server**. For direct HTTP choose the HTTP transport, paste `https://mcp-server.zomato.com/mcp`, name it `zomato-mcp-server` and choose Copilot Global. If you use direct HTTP, Node is optional. Skip the bridge if sign-in succeeds.

**Alternative tested on Windows.** The direct client received an OAuth registration denial in the original setup. For an authorised client, Zomato also documents the [mcp-remote](https://github.com/punkpeye/mcp-remote) transport. It runs third-party software locally. Review the package and version before using it. Version 0.19.0 was used in the tested session. Check upstream for fixes before installing.

Open the Copilot user file in PowerShell with `code "$HOME\.copilot\mcp-config.json"` or open `~/.copilot/mcp-config.json`. If COPILOT_HOME is set, use that directory instead. Under [Copilot configuration](https://code.visualstudio.com/docs/agents/reference/mcp-configuration), merge this server entry into the existing mcpServers object. Replace only a previous entry of the same name. Keep other servers intact.

```json
{
  "mcpServers": {
    "zomato-mcp-server": {
      "type": "stdio",
      "command": "npx.cmd",
      "args": ["-y", "mcp-remote@0.19.0", "https://mcp-server.zomato.com/mcp"],
      "tools": [
        "get_saved_addresses_for_user",
        "get_restaurants_for_keyword",
        "get_restaurant_menu_by_categories",
        "get_menu_items_listing",
        "create_cart"
      ]
    }
  }
}
```

On macOS or Linux change npx.cmd to npx. Keep this configuration outside Git. Global servers may be available in other workspaces. In a remote VS Code window configure the host running the agent. Older editor-managed mcp.json files use a different top-level key. Do not paste the Copilot file into those.

## 3. Authenticate and verify

1. Save the file. Open **MCP: List Servers**, select the server and choose **Start Server** or **Authenticate**. Stop and restart it if you replaced an entry.
2. Complete OAuth on the provider’s sign-in page. Enter the mobile number and OTP only there. Never paste credentials, redirect URLs or tokens into Copilot or an issue.
3. Use **Show Output** to confirm tool discovery. In Agent chat, open **Configure Tools**. Enable the minimum tools needed for this session. Keep checkout and payment disabled, retain manual tool approvals and check the discovered names. Tool discovery alone does not verify account access.
4. In a new Agent chat try a read-only request.

```text
Use Zomato MCP to check whether Aariyaas Grand, Kottayam is serviceable
at my selected location and report today's Masala Dosa price and stock.
Do not display my address, create a cart or place an order.
```

The included prompt targets this restaurant. If it is outside your delivery area, stop. For an authorised test elsewhere use a separate working copy, adapt the restaurant and dish mappings in the prompt and README, and keep location details local. Python accepts only the documented keys.

## 4. Test the comparison

```text
/zomato-optimizer masala kshake
```

Review the permission prompt. Even a test can replace your active cart and leave the last basket in the app. Decline if needed. For two distinct dishes expect up to three unique quotes. Confirm exact quantities, offer codes, final totals and savings against one order. No checkout is needed. If the shortcut is missing, open the prompt file and run it from the editor. Do not accept estimates in place of a failed quote.

## Troubleshooting

| Symptom | Next step |
|---|---|
| Opening the endpoint returns invalid_token | Begin OAuth from the MCP client. A browser visit alone supplies no token. |
| Client ID requested or registration denied | Cancel and check Show Output. Consult the provider’s approved redirect list. Contact Zomato for persistent denials. Do not invent credentials. |
| No tools in chat | Verify the active profile, server status, chat tool selection and remote host. Start a fresh chat. |
| StoreOfflineError | Stop. Verify ordering hours and delivery availability in the app. In-stock dishes do not guarantee an open store. |
| No get_cart_offers | The comparison uses the applied promo and final amount from create_cart. It cannot enumerate every coupon. |
| Missing quote, changed menu, timeout or rate limit | Stop. Wait for availability and start a new session. Never combine different runs. |
| CLI prints only a run ID | Use the slash command for orchestration. Python has no network client. |

For bridge diagnostics only, the following lists tools after authorisation and then exits. Do not publish its raw output.

```powershell
npx.cmd -p mcp-remote@0.19.0 mcp-remote-client https://mcp-server.zomato.com/mcp
```
