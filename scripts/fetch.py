"""Writes weather.json: the weather now at each Walkabout trail, as four 0..1 amounts the world reads directly.

Data: Open-Meteo (https://open-meteo.com), CC BY 4.0. No key needed.
If the request fails the script exits non-zero and the old weather.json stays; the world ignores a file older
than 6 hours and falls back to fair weather.
"""
import json, sys, time, urllib.request

TRAILS = {
    # id: (latitude, longitude, name)
    "walterbean": (43.47, -80.44, "Walter Bean Grand River Trail, Waterloo, ON"),
    "lakelouise": (51.4166, -116.2179, "Lake Louise lakeshore, Banff, AB"),
}
CURRENT = "temperature_2m,is_day,precipitation,rain,showers,snowfall,weather_code,cloud_cover,wind_speed_10m,visibility,snow_depth"


def clamp(x):
    return max(0.0, min(1.0, x))


def amounts(c):
    code = int(c.get("weather_code") or 0)
    cloud = float(c.get("cloud_cover") or 0)
    rain_mm = float(c.get("rain") or 0) + float(c.get("showers") or 0)
    snow_cm = float(c.get("snowfall") or 0)
    vis = float(c.get("visibility") if c.get("visibility") is not None else 20000)
    # WMO codes: 45/48 fog, 51-67 drizzle and rain, 71-77 snow, 80-82 rain showers, 85-86 snow showers, 95+ storms
    raining = rain_mm > 0.05 or code in range(51, 68) or code in (80, 81, 82, 95, 96, 99)
    snowing = snow_cm > 0.02 or code in range(71, 78) or code in (85, 86)
    rain = clamp(rain_mm / 3.0) if raining else 0.0
    if raining: rain = max(rain, 0.35)
    snow = clamp(snow_cm / 1.0) if snowing else 0.0
    if snowing: snow = max(snow, 0.35)
    fog = clamp((8000.0 - vis) / 7000.0)
    if code in (45, 48): fog = max(fog, 0.85)
    over = clamp((cloud - 35.0) / 55.0)
    if raining or snowing or code in (45, 48): over = max(over, 0.85)
    return {
        "overcast": round(over, 2), "rain": round(rain, 2), "snow": round(snow, 2), "fog": round(fog, 2),
        "windKmh": c.get("wind_speed_10m"), "tempC": c.get("temperature_2m"), "code": code,
        "snowDepthM": c.get("snow_depth"), "isDay": c.get("is_day"), "time": c.get("time"),
    }


def main():
    ids = list(TRAILS)
    lat = ",".join(str(TRAILS[i][0]) for i in ids)
    lon = ",".join(str(TRAILS[i][1]) for i in ids)
    url = ("https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s&current=%s&timezone=UTC"
           % (lat, lon, CURRENT))
    req = urllib.request.Request(url, headers={"User-Agent": "walkabout-weather"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if isinstance(data, dict): data = [data]
    out = {"updated": int(time.time()), "source": "Open-Meteo.com (CC BY 4.0)", "trails": {}}
    for i, d in zip(ids, data):
        out["trails"][i] = amounts(d["current"])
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
