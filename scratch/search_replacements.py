import asyncio
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from backend.six_mcp_client import SixMcpClient

async def main():
    # Load .env manually
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    env_path = os.path.join(base_dir, ".env")
    if os.path.exists(env_path):
        with open(env_path, "r") as f:
            for line in f:
                if "=" in line and not line.startswith("#"):
                    k, v = line.strip().split("=", 1)
                    os.environ[k.strip()] = v.strip()

    client = SixMcpClient()
    
    searches = [
        "Swiss Biotech",
        "Euro Stoxx Tech",
        "Reforestation",
        "Swiss Re"
    ]
    
    for s in searches:
        print(f"\nSearching for '{s}':")
        hits = await client.find_instrument(s, size=5)
        for i, h in enumerate(hits, 1):
            print(f"  {i}. {h['name']} (Valor: {h['valor']}, MIC: {h['mic']}, ISIN: {h['isin']})")

if __name__ == "__main__":
    asyncio.run(main())
