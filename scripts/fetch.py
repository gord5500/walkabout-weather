import datetime, json, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

TRAILS = {
    # id: (latitude, longitude, name)
    "walterbean": (43.519, -80.478, "Walter Bean Grand River Trail, Waterloo, ON"),
    "lakelouise": (51.417, -116.217, "Lake Louise lakeshore, Banff National Park, AB"),
    "skyline": (46.746, -60.886, "Skyline Trail, Cape Breton Highlands, NS"),
    "hautesgorges": (47.869, -70.487, "Le Riverain, Hautes-Gorges, QC"),
    "grasslands": (49.141, -107.630, "Three Sisters Trail, Grasslands, SK"),
    "sleepinggiant": (48.340, -88.822, "Kabeyun Trail, Sleeping Giant, ON"),
}
URL = "https://geo.weather.gc.ca/geomet?"
LAYERS = {
    # key: (layer, may the answer be empty). An empty answer means "nothing here" for the hourly amounts.
    "cloud": ("HRDPS.CONTINENTAL_NT", False),                      # %
    "wind": ("HRDPS.CONTINENTAL_WSPD", False),                     # m/s
    "temp": ("HRDPS.CONTINENTAL_TT", False),                       # C
    "depth": ("HRDPS.CONTINENTAL_SD", True),                       # m
    "rain": ("HRDPS.CONTINENTAL.DIAG_RN_PT1H", True),              # mm in the hour
    "freezing": ("HRDPS.CONTINENTAL.DIAG_FR_PT1H", True),          # mm in the hour
    "snow": ("HRDPS.CONTINENTAL.DIAG_SN_PT1H", True),              # mm of water in the hour, about 1 cm of snow per mm
    "fogvis": ("HRDPS-WEonG_2.5km_LiquidFogVisibility", True),     # m
}


def clamp(x):
    return max(0.0, min(1.0, x))


def value(trail, key, hour):
    lat, lon, _ = TRAILS[trail]
    layer, empty_ok = LAYERS[key]
    q = {"service": "WMS", "version": "1.3.0", "request": "GetFeatureInfo", "crs": "EPSG:4326",
         "bbox": "%f,%f,%f,%f" % (lat - 0.05, lon - 0.05, lat + 0.05, lon + 0.05), "width": 11, "height": 11,
         "i": 5, "j": 5, "layers": layer, "query_layers": layer, "info_format": "application/json", "time": hour}
    req = urllib.request.Request(URL + urllib.parse.urlencode(q), headers={"User-Agent": "walkabout-weather"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                d = json.load(r)          # an error comes back as XML, which fails here
            f = d.get("features")
            if f: return float(f[0]["properties"]["value"])
            if empty_ok: return None
            raise ValueError("no value")
        except Exception as e:
            err = e
            time.sleep(2 * (attempt + 1))
    raise RuntimeError("%s %s: %s" % (trail, layer, err))


def amounts(c, hour):
    rain_mm = (c["rain"] or 0.0) + (c["freezing"] or 0.0)
    snow_mm = c["snow"] or 0.0
    vis = c["fogvis"] if c["fogvis"] is not None else 20000.0
    raining, snowing = rain_mm > 0.05, snow_mm > 0.02
    rain = max(clamp(rain_mm / 3.0), 0.35) if raining else 0.0
    snow = max(clamp(snow_mm / 1.0), 0.35) if snowing else 0.0
    fog = clamp((8000.0 - vis) / 7000.0)
    if vis < 1000.0: fog = max(fog, 0.85)
    over = clamp((c["cloud"] - 35.0) / 55.0)
    if raining or snowing or vis < 1000.0: over = max(over, 0.85)
    return {
        "overcast": round(over, 2), "rain": round(rain, 2), "snow": round(snow, 2), "fog": round(fog, 2),
        "windKmh": round(c["wind"] * 3.6, 1), "tempC": round(c["temp"], 1),
        "snowDepthM": round(c["depth"] or 0.0, 2), "time": hour,
    }


def main():
    hour = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:00:00Z")
    jobs = [(t, k) for t in TRAILS for k in LAYERS]
    with ThreadPoolExecutor(4) as ex:
        got = dict(zip(jobs, ex.map(lambda j: value(j[0], j[1], hour), jobs)))
    out = {"updated": int(time.time()), "source": "Data Source: Environment and Climate Change Canada", "trails": {}}
    for t in TRAILS:
        out["trails"][t] = amounts({k: got[(t, k)] for k in LAYERS}, hour)
    with open("weather.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    print(json.dumps(out))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("fetch failed:", e, file=sys.stderr)
        sys.exit(1)
