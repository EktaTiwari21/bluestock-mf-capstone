"""Day 1: Fetch live historical NAV data from the public mfapi.in REST API.

Downloads JSON NAV history for the 6 schemes specified in the capstone brief
and stores each response as a raw CSV inside ``data/raw/``.

Note: 5 of the 6 AMFI codes listed in the capstone PDF resolve to different
live schemes on mfapi.in; these files are retained separately in ``data/raw/``
and excluded from ``data/db/bluestock_mf.db``.
"""

import requests
import pandas as pd
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"

# All six schemes requested in the Day 1 instructions
SCHEMES = {
    125497: "hdfc_top_100",
    119551: "sbi_bluechip",
    120503: "icici_bluechip",
    118632: "nippon_large_cap",
    119092: "axis_bluechip",
    120841: "kotak_bluechip"
}


def fetch_nav(scheme_code, scheme_name):

    url = f"https://api.mfapi.in/mf/{scheme_code}"

    try:
        print(f"\nFetching {scheme_name} ({scheme_code})...")

        response = requests.get(url, timeout=30)
        response.raise_for_status()

        payload = response.json()

        if not isinstance(payload, dict) or not payload.get("data"):
            print(f"No NAV data returned for {scheme_code}")
            return

        nav_df = pd.DataFrame(payload["data"])

        # Retain useful scheme information
        nav_df["amfi_code"] = scheme_code

        if "meta" in payload:
            nav_df["scheme_name"] = payload["meta"].get(
                "scheme_name", scheme_name
            )

        output_file = RAW_DIR / f"{scheme_code}_{scheme_name}_nav.csv"

        nav_df.to_csv(output_file, index=False)

        print(f"Saved: {output_file.name}")
        print(f"Records: {len(nav_df)}")
        print(nav_df.head())

    except requests.RequestException as error:
        print(f"API request failed for {scheme_code}: {error}")

    except (ValueError, KeyError) as error:
        print(f"Invalid API response for {scheme_code}: {error}")


def main():

    RAW_DIR.mkdir(parents=True, exist_ok=True)

    for code, name in SCHEMES.items():
        fetch_nav(code, name)

    print("\nNAV DATA FETCH COMPLETED")


if __name__ == "__main__":
    main()
