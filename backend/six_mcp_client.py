import os
import asyncio
from typing import List, Dict, Any, Optional
from fastmcp import Client
from logger import get_logger

logger = get_logger("six_mcp_client")

def parse_table(text: str) -> List[Dict[str, str]]:
    """Parse tab-separated table returned by SIX MCP tools into list of dicts."""
    if not text:
        return []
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

import time

class SixMcpClient:
    _price_cache = {}  # Class-level cache: listing_id -> (timestamp, price_dict)
    _cache_ttl = 86400  # 24 hours in seconds

    def __init__(self):
        self.token = os.environ.get("SIX_MCP_TOKEN")
        self.url = os.environ.get("SIX_MCP_URL", "https://ca-mcpwebapi-tools.nicepebble-599ed11f.westeurope.azurecontainerapps.io/mcp")
        self.configured = bool(self.token) and not self.token.startswith("your_")
        self._semaphore = None
        
        if not self.configured:
            logger.warning("SIX_MCP_TOKEN not configured or using placeholder. Live data calls will fallback.")

    async def _call_tool_safe(self, tool_name: str, args: Dict[str, Any]) -> Optional[str]:
        """Call an MCP tool asynchronously with safety checks and rate-limiting."""
        if not self.configured:
            return None
        if self._semaphore is None:
            self._semaphore = asyncio.Semaphore(2)
        async with self._semaphore:
            await asyncio.sleep(0.25) # 250ms spacing to maintain <= 4 requests/sec
            try:
                async def do_call():
                    async with Client(self.url, auth=self.token) as client:
                        res = await client.call_tool(tool_name, args)
                        return "".join([c.text for c in res.content if hasattr(c, "text")])
                return await asyncio.wait_for(do_call(), timeout=5.0)
            except Exception as e:
                logger.error(f"Error calling SIX MCP tool '{tool_name}': {e}")
                return None

    async def find_instrument(self, text: str, size: int = 5) -> List[Dict[str, str]]:
        """Search for an instrument by name or symbol."""
        raw = await self._call_tool_safe("find_instrument", {"text": text, "size": size})
        if not raw:
            return []
        
        try:
            rows = parse_table(raw)
            results = []
            for r in rows:
                results.append({
                    "isin": r.get("hit.isin", ""),
                    "name": r.get("hit.instrumentShortName", r.get("hit.instrumentName", "")),
                    "type": r.get("hit.instrumentType", ""),
                    "valor": r.get("hit.valor", ""),
                    "mic": r.get("hit.mostLiquidMarket.mic", ""),
                    "exchange": r.get("hit.mostLiquidMarket.shortName", ""),
                    "issuer": r.get("hit.issuer.longName", "")
                })
            return results
        except Exception as e:
            logger.error(f"Failed to parse find_instrument results: {e}")
            return []

    async def get_stock_price(self, valor: str, mic: str) -> Optional[Dict[str, Any]]:
        """Get live-ish pricing data and metadata for a given Valor and MIC."""
        if not valor or not mic:
            return None
            
        listing_id = f"{valor}_{mic}"
        now = time.time()
        if listing_id in SixMcpClient._price_cache:
            cache_time, cached_val = SixMcpClient._price_cache[listing_id]
            if now - cache_time < SixMcpClient._cache_ttl:
                logger.info(f"Returning cached price for listing: {listing_id}")
                return cached_val

        logger.info(f"Fetching live price for listing: {listing_id}")
        
        # 1. Fetch EOD snapshot and listing base in parallel
        eod_task = self._call_tool_safe("end_of_day_snapshot", {
            "mode": "execute",
            "listing_ids": [listing_id],
            "fields": ["close.value", "close.timestamp", "open.value"]
        })
        
        listing_task = self._call_tool_safe("listing_base", {
            "mode": "execute",
            "listing_ids": [listing_id],
            "fields": ["ticker", "listingCurrency", "listingShortName"]
        })
        
        eod_raw, listing_raw = await asyncio.gather(eod_task, listing_task)
        
        eod_rows = parse_table(eod_raw) if eod_raw else []
        listing_rows = parse_table(listing_raw) if listing_raw else []
        
        snap = eod_rows[0] if eod_rows else {}
        listing = listing_rows[0] if listing_rows else {}
        
        # Check if EOD is empty, try intraday as fallback
        close_val = snap.get("close.value")
        open_val = snap.get("open.value")
        timestamp = snap.get("close.timestamp")
        
        if not close_val or close_val == "":
            logger.info(f"EOD snapshot returned empty close for {listing_id}. Trying intraday_snapshot.")
            intra_raw = await self._call_tool_safe("intraday_snapshot", {
                "mode": "execute",
                "listing_ids": [listing_id],
                "fields": ["last.value", "last.timestamp", "open.value"]
            })
            intra_rows = parse_table(intra_raw) if intra_raw else []
            if intra_rows:
                intra_snap = intra_rows[0]
                close_val = intra_snap.get("last.value")
                open_val = intra_snap.get("open.value")
                timestamp = intra_snap.get("last.timestamp")
                
        if not close_val or close_val == "":
            logger.warning(f"No price found for listing {listing_id} (EOD and Intraday returned empty).")
            return None
            
        try:
            close = float(close_val)
            open_p = float(open_val) if open_val else close
            change = close - open_p
            change_percent = (change / open_p * 100.0) if open_p != 0 else 0.0
            
            res_val = {
                "ticker": listing.get("ticker", ""),
                "name": listing.get("listingShortName", ""),
                "price": round(close, 2),
                "open": round(open_p, 2),
                "change_percent": round(change_percent, 2),
                "currency": listing.get("listingCurrency", "CHF"),
                "timestamp": timestamp or ""
            }
            SixMcpClient._price_cache[listing_id] = (time.time(), res_val)
            return res_val
        except Exception as e:
            logger.error(f"Failed to parse price numbers for {listing_id}: {e}")
            return None

def run_sync(coro):
    """Run an async coroutine synchronously using a single-threaded executor to avoid event loop conflicts."""
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(lambda: asyncio.run(coro))
        return future.result()
