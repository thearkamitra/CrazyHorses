import asyncio
import os
import sys

# Ensure backend directory is in path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.six_mcp_client import SixMcpClient

async def main():
    # Load .env manually if running standalone
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    env_path = os.path.join(base_dir, ".env")
    if os.path.exists(env_path):
        with open(env_path, "r") as f:
            for line in f:
                if "=" in line and not line.startswith("#"):
                    k, v = line.strip().split("=", 1)
                    os.environ[k.strip()] = v.strip()

    client = SixMcpClient()
    
    print("\n--- Test find_instrument ---")
    hits = await client.find_instrument("Microsoft")
    print(f"Hits count: {len(hits)}")
    for h in hits[:2]:
        print(f"  Name: {h['name']}, Valor: {h['valor']}, MIC: {h['mic']}, ISIN: {h['isin']}")
        
    print("\n--- Test get_stock_price for Microsoft (951692, XNAS) ---")
    msft_price = await client.get_stock_price("951692", "XNAS")
    print("MSFT Price Info:", msft_price)
    
    print("\n--- Test get_stock_price for Nestlé (3886335, XSWX) ---")
    nestle_price = await client.get_stock_price("3886335", "XSWX")
    print("Nestle Price Info (Expected: None or warning):", nestle_price)

if __name__ == "__main__":
    asyncio.run(main())
