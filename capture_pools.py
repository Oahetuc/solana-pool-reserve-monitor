"""Capture a fixed set of Solana pools using the CoinGecko Analyst API."""
import argparse
import json
import os
import re
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

API = "https://pro-api.coingecko.com/api/v3/onchain/networks/solana/pools"
ADDRESS = re.compile(r"[1-9A-HJ-NP-Za-km-z]{32,44}")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def capture(addresses, key):
    opener = build_opener(NoRedirect())
    pools = []
    for address in addresses:
        request = Request(
            f"{API}/{address}",
            headers={"x-cg-pro-api-key": key, "Accept": "application/json"},
        )
        with opener.open(request, timeout=15) as response:
            pool = json.load(response)["data"]
        attributes = pool["attributes"]
        if pool["type"] != "pool" or pool["id"] != f"solana_{address}" or attributes["address"] != address:
            raise ValueError(f"response did not match the requested pool: {address}")
        pools.append(pool)
    return {
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source": "coingecko",
        "data": pools,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("addresses", nargs="+", help="Solana liquidity pool addresses")
    args = parser.parse_args()
    if any(not ADDRESS.fullmatch(address) for address in args.addresses):
        parser.error("use Solana pool addresses in base58 format")
    if len(set(args.addresses)) != len(args.addresses):
        parser.error("pool addresses must be unique")
    key = os.environ.get("COINGECKO_API_KEY")
    if not key:
        parser.error("COINGECKO_API_KEY is required")
    try:
        print(json.dumps(capture(args.addresses, key), ensure_ascii=False, indent=2))
    except HTTPError as exc:
        parser.exit(1, f"CoinGecko returned HTTP {exc.code}.\n")
    except (URLError, TimeoutError, ValueError, TypeError, KeyError) as exc:
        parser.exit(1, f"Could not capture the requested pools ({type(exc).__name__}).\n")


if __name__ == "__main__":
    main()
