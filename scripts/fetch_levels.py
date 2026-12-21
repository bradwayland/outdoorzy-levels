"""Fetch current lake levels and dam releases from the U.S. Army Corps of Engineers
(Access to Water, water.usace.army.mil) into data/<district>.json, keeping a 45-day daily history.

Each file: {"updated": iso, "p": {code: {n, lat, lon, st, cur: {label: [value, time, delta24, unit]},
            lv: {label: ft}, h: [[date, elev, outflow], ...]}}}
"""
import datetime, json, os, sys, time, urllib.request

API = "https://water.usace.army.mil/cda/reporting/providers"
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
KEEP = {"Elevation", "Outflow", "Inflow", "Elevation Tailwater", "Power Generation", "Water Temperature",
        "Percent Conservation Pool", "Percent Flood Pool", "Stage Tailwater"}
DAYS = 45


def get(url):
    for i in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "outdoorzy-levels/1.0 (+https://outdoorzy.com/about/)"})
            return json.load(urllib.request.urlopen(req, timeout=120))
        except Exception as e:  # noqa: BLE001
            if i == 3:
                raise
            time.sleep(10 * (i + 1))


def main():
    now = datetime.datetime.now(datetime.timezone.utc)
    today = now.date().isoformat()
    cutoff = (now.date() - datetime.timedelta(days=DAYS)).isoformat()
    provs = [p["provider"] if "provider" in p else p["slug"] for p in get(API)]
    ok = 0
    for pv in sorted({p.lower() for p in provs}):
        try:
            locs = get(f"{API}/{pv}/locations?f=geojson")
        except Exception as e:  # noqa: BLE001
            print(pv, "failed", e, file=sys.stderr)
            continue
        locs = locs.get("features", locs) if isinstance(locs, dict) else locs
        path = os.path.join(OUT, pv + ".json")
        old = json.load(open(path)).get("p", {}) if os.path.exists(path) else {}
        out = {}
        for L in locs:
            ts = {t["label"]: t for t in (L.get("timeseries") or []) if t.get("label") in KEEP and t.get("latest_value") is not None}
            if "Elevation" not in ts and L.get("kind") != "PROJECT":
                continue
            if not ts:
                continue
            g = (L.get("geometry") or {}).get("coordinates") or [None, None]
            cur = {}
            for lab, t in ts.items():
                if (t.get("latest_time") or "") < cutoff:
                    continue  # stale series
                cur[lab] = [round(t["latest_value"], 2), t.get("latest_time"), round(t.get("delta24hr") or 0, 2), t.get("unit")]
            if not cur:
                continue
            lv = {}
            for l in L.get("levels") or []:
                if l.get("base_parameter") == "Elev" and isinstance(l.get("latest_value"), (int, float)):
                    lv[l["label"]] = l["latest_value"]
            code = L["code"]
            h = [x for x in (old.get(code, {}).get("h") or []) if x[0] >= cutoff and x[0] != today]
            e = cur.get("Elevation", [None])[0]
            q = cur.get("Outflow", [None])[0]
            if e is not None or q is not None:
                h.append([today, e, q])
            out[code] = {"n": L.get("public_name") or code, "lat": g[1], "lon": g[0], "st": L.get("state"), "k": L.get("kind"),
                         "cur": cur, "lv": lv, "h": h}
        if out:
            json.dump({"updated": now.isoformat(timespec="minutes"), "p": out}, open(path, "w"), separators=(",", ":"))
            ok += 1
            print(pv, len(out), file=sys.stderr)
    print("districts:", ok)


if __name__ == "__main__":
    main()
