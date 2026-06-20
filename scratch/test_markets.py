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
        try:
            print("\n=== instrument_markets for Nestlé ===")
            res = await client.call_tool("instrument_markets", {
                "mode": "execute",
                "valors": ["3886335"],
                "fields": ["mic", "marketShortName", "marketCountry", "listingCurrency", "ticker"]
            })
            text = "".join([c.text for c in res.content if hasattr(c, "text")])
            rows = parse_table(text)
            for r in rows:
                print(r)
        except Exception as e:
            print("Error:", e)

if __name__ == "__main__":
    asyncio.run(main())
