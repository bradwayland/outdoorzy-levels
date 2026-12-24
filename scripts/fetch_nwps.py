"""Download current lake elevations for the gauges in data/nwps_gauges.json from the National Weather Service
water API and write them in the same shape as the Corps files (data/levels/noaa.json), so lake pages show them
with the same card:  {"updated", "p": {lid: {n, lat, lon, st, k, cur{"Elevation": [ft, time, change_24h, "ft"]},
lv{}, h[[date, ft, null]]}}}

Usage: python fetch_nwps.py [gauges.json] [out_dir]   (defaults: data/nwps_gauges.json, data/levels)
"""
import datetime, json, os, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAUGES = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "data", "nwps_gauges.json")
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "data", "levels")
API = "https://api.water.noaa.gov/nwps/v1/gauges/{}/stageflow/observed"


def get(lid):
    for i in range(3):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(API.format(lid), headers={"User-Agent": "outdoorzy.com lake levels"}), timeout=60))
        except Exception:
            time.sleep(2 + 3 * i)
    return None


def parse(meta, d):
    pts = [(x["validTime"], x["primary"]) for x in (d or {}).get("data", []) if x.get("primary") not in (None, -999, -9999)]
    if not pts:
        return None
    pts.sort()
    t, v = pts[-1]
    now = datetime.datetime.fromisoformat(t.replace("Z", "+00:00"))
    ago = [p for p in pts if datetime.datetime.fromisoformat(p[0].replace("Z", "+00:00")) <= now - datetime.timedelta(hours=23)]
    d24 = round(v - ago[-1][1], 2) if ago else None
    daily = {}
    for tt, vv in pts:
        daily[tt[:10]] = vv  # last reading of each day
    return dict(meta, k="NWS", cur={"Elevation": [round(v, 2), t, d24, "ft"]}, lv={},
                h=[[k, round(x, 2), None] for k, x in sorted(daily.items())])


def main():
    gauges = json.load(open(GAUGES))
    with ThreadPoolExecutor(6) as ex:
        raw = dict(zip(gauges, ex.map(get, gauges)))
    p = {}
    for lid, meta in gauges.items():
        r = parse(meta, raw[lid])
        if r:
            p[lid] = r
    os.makedirs(OUT, exist_ok=True)
    json.dump({"updated": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), "p": p},
              open(os.path.join(OUT, "noaa.json"), "w"), separators=(",", ":"))
    print(f"NWS: {len(p)} of {len(gauges)} lake gauges reporting", file=sys.stderr)


if __name__ == "__main__":
    main()
