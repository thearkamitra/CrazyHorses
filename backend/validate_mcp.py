import os
import asyncio
from fastmcp import Client

def parse_table(text: str) -> list[dict[str, str]]:
    """Helper to parse tab-separated values from SIX MCP tools."""
    lines = [line.strip() for line in text.strip().split("\n") if line.strip()]
    if len(lines) < 2:
        return []
    headers = lines[0].split("\t")
    rows = []
    for line in lines[1:]:
        cells = line.split("\t")
        row = {}
        for idx, header in enumerate(headers):
            row[header] = cells[idx] if idx < len(cells) else ""
        rows.append(row)
    return rows

async def run_validation():
    # Load env variables manually if needed
    base_dir = os.path.dirname(os.path.abspath(__file__))
    root_dir = os.path.abspath(os.path.join(base_dir, ".."))
    env_path = os.path.join(root_dir, ".env")
    if os.path.exists(env_path):
        with open(env_path, "r") as f:
            for line in f:
                if "=" in line and not line.startswith("#"):
                    k, v = line.strip().split("=", 1)
                    os.environ[k.strip()] = v.strip()

    token = os.environ.get("SIX_MCP_TOKEN")
    url = os.environ.get("SIX_MCP_URL", "https://ca-mcpwebapi-tools.nicepebble-599ed11f.westeurope.azurecontainerapps.io/mcp")
    
    if not token:
        print("[Error] SIX_MCP_TOKEN is not configured in environment.")
        return
        
    print(f"Connecting to SIX MCP at: {url}")
    print(f"Auth Token (masked): ...{token[-6:]}")
    
    # Core tools we need for our advisory agents
    required_tools = [
        "find_instrument",
        "end_of_day_snapshot",
        "listing_base",
        "instrument_base",
        "instrument_symbology"
    ]
    
    async with Client(url, auth=token) as client:
        print("\n=== STEP 1: Discovery & Validation of Tools ===")
        # List tools
        tools = await client.list_tools()
        discovered_names = {t.name for t in tools}
        
        all_exist = True
        print(f"Discovered {len(discovered_names)} tools on SIX MCP server:")
        for name in sorted(discovered_names):
            status = "✓" if name in required_tools else " "
            print(f" {status} [{name}]")
            
        print("\nChecking required tools:")
        for t in required_tools:
            if t in discovered_names:
                print(f" ✓ Tool '{t}' exists.")
            else:
                print(f" ✗ Tool '{t}' is MISSING!")
                all_exist = False
                
        if not all_exist:
            print("\n[Warning] Some required tools are missing. Agent features may fail or fallback.")
        else:
            print("\n✓ All required tools exist on the SIX MCP server.")
            
        print("\n=== STEP 2: Query Validation for Key Assets ===")
        
        # Test 1: Find Instrument
        search_queries = ["Microsoft", "NVIDIA", "Nestle"]
        for q in search_queries:
            print(f"\nSearching for '{q}' via find_instrument...")
            try:
                res = await client.call_tool("find_instrument", {"text": q, "size": 3})
                # Result format: CallToolResult
                text_content = "".join([c.text for c in res.content if hasattr(c, "text")])
                rows = parse_table(text_content)
                if rows:
                    print(f"Hits for '{q}':")
                    for i, r in enumerate(rows, 1):
                        name = r.get("hit.instrumentShortName", r.get("hit.instrumentName", "Unknown"))
                        valor = r.get("hit.valor", "Unknown")
                        mic = r.get("hit.mostLiquidMarket.mic", "Unknown")
                        isin = r.get("hit.isin", "Unknown")
                        print(f"  {i}. {name} (Valor: {valor}, MIC: {mic}, ISIN: {isin})")
                else:
                    print(f"  No hits found for '{q}'. Raw response: {text_content[:200]}")
            except Exception as e:
                print(f"  [Error] Failed to search '{q}': {e}")
                
        # Test 2: End-of-Day Snapshot for Nestlé (3886335_XSWX)
        nestle_listing = "3886335_XSWX"
        print(f"\nFetching EOD snapshot for Nestlé ({nestle_listing})...")
        try:
            res = await client.call_tool("end_of_day_snapshot", {
                "mode": "execute",
                "listing_ids": [nestle_listing],
                "fields": ["close.value", "close.timestamp", "open.value"]
            })
            text_content = "".join([c.text for c in res.content if hasattr(c, "text")])
            rows = parse_table(text_content)
            if rows:
                row = rows[0]
                close_val = row.get("close.value", "N/A")
                timestamp = row.get("close.timestamp", "N/A")
                print(f"  Nestlé EOD Close: {close_val} (as of {timestamp})")
            else:
                print(f"  No snapshot data found. Raw: {text_content[:200]}")
        except Exception as e:
            print(f"  [Error] Failed to fetch Nestlé EOD price: {e}")

        # Test 3: Listing Base for Microsoft (951692_XNAS)
        msft_listing = "951692_XNAS"
        print(f"\nFetching listing base for Microsoft ({msft_listing})...")
        try:
            res = await client.call_tool("listing_base", {
                "mode": "execute",
                "listing_ids": [msft_listing],
                "fields": ["ticker", "listingCurrency", "listingShortName"]
            })
            text_content = "".join([c.text for c in res.content if hasattr(c, "text")])
            rows = parse_table(text_content)
            if rows:
                row = rows[0]
                ticker = row.get("ticker", "N/A")
                currency = row.get("listingCurrency", "N/A")
                name = row.get("listingShortName", "N/A")
                print(f"  Microsoft Info: {name} (Ticker: {ticker}, Currency: {currency})")
            else:
                print(f"  No listing base data found. Raw: {text_content[:200]}")
        except Exception as e:
            print(f"  [Error] Failed to fetch Microsoft listing base: {e}")

if __name__ == "__main__":
    asyncio.run(run_validation())
