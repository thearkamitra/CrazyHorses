import asyncio
import os
from fastmcp import Client

def parse_table(text: str) -> list[dict[str, str]]:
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

async def main():
    token = os.environ.get("SIX_MCP_TOKEN", "hk_1c0e15087552fc58aaef4cbc8e8bee5e")
    url = "https://ca-mcpwebapi-tools.nicepebble-599ed11f.westeurope.azurecontainerapps.io/mcp"
    
    async with Client(url, auth=token) as client:
        # Test Swiss listings on XSWX and alternative venues
        listings = [
            "3886335_XSWX", # Nestlé XSWX
            "3886335_XFRA", # Nestlé Frankfurt
            "3886335_XETR", # Nestlé Xetra
            "1203204_XSWX", # Roche XSWX
            "1200526_XSWX", # Novartis XSWX
            "24476758_XSWX", # UBS XSWX
        ]
        
        for listing in listings:
            print(f"\n--- Testing {listing} ---")
            try:
                res = await client.call_tool("end_of_day_snapshot", {
                    "mode": "execute",
                    "listing_ids": [listing],
                    "fields": ["close.value", "close.timestamp", "open.value"]
                })
                text = "".join([c.text for c in res.content if hasattr(c, "text")])
                rows = parse_table(text)
                print("EOD:", rows)
            except Exception as e:
                print("EOD Error:", e)

            try:
                res = await client.call_tool("intraday_snapshot", {
                    "mode": "execute",
                    "listing_ids": [listing],
                    "fields": ["last.value", "last.timestamp", "open.value"]
                })
                text = "".join([c.text for c in res.content if hasattr(c, "text")])
                rows = parse_table(text)
                print("Intraday:", rows)
            except Exception as e:
                print("Intraday Error:", e)

if __name__ == "__main__":
    asyncio.run(main())
