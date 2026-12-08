# Walkabout weather

The current weather at each Walkabout trail, for the VRChat world to read when a group picks Live weather.

- `weather.json` is served by GitHub Pages and refreshed every 30 minutes by `.github/workflows/update.yml`.
- `scripts/fetch.py` asks Open-Meteo for the current conditions and turns them into four 0 to 1 amounts:
  `overcast`, `rain`, `snow` (falling) and `fog`, plus the raw temperature, wind, weather code and snow depth.
- `updated` is a Unix time. The world treats a file older than 6 hours as missing and shows fair weather.

Weather data by [Open-Meteo.com](https://open-meteo.com/), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
