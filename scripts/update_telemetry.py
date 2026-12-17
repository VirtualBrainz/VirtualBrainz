import json
import urllib.request
import urllib.parse
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from pathlib import Path

NODES = [
    {
        "code": "MEX",
        "city": "MEXICO CITY",
        "tz": "America/Mexico_City",
        "lat": 19.4326,
        "lon": -99.1332,
        "primary": True,
    },
    {
        "code": "NYC",
        "city": "NEW YORK",
        "tz": "America/New_York",
        "lat": 40.7128,
        "lon": -74.0060,
        "primary": False,
    },
    {
        "code": "LON",
        "city": "LONDON",
        "tz": "Europe/London",
        "lat": 51.5074,
        "lon": -0.1278,
        "primary": False,
    },
    {
        "code": "TYO",
        "city": "TOKYO",
        "tz": "Asia/Tokyo",
        "lat": 35.6762,
        "lon": 139.6503,
        "primary": False,
    },
]


def wmo_info(code: int, is_day: int) -> tuple[str, str]:
    if code == 0:
        return ("CLEAR SKY", "sun" if is_day else "moon")
    if code in (1, 2):
        return ("PARTLY CLOUDY", "partly" if is_day else "cloud")
    if code == 3:
        return ("OVERCAST", "cloud")
    if code in (45, 48):
        return ("FOG / MIST", "cloud")
    if code in (51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82):
        return ("RAIN", "rain")
    if code in (71, 73, 75, 77, 85, 86):
        return ("SNOW", "cloud")
    if code in (95, 96, 99):
        return ("THUNDERSTORM", "storm")
    return ("NOMINAL", "cloud")


def fetch_weather(lat: float, lon: float, tz: str) -> tuple[dict, int]:
    params = urllib.parse.urlencode(
        {
            "latitude": lat,
            "longitude": lon,
            "current": "temperature_2m,relative_humidity_2m,is_day,weather_code,wind_speed_10m",
            "timezone": tz,
        }
    )
    url = f"https://api.open-meteo.com/v1/forecast?{params}"
    req = urllib.request.Request(url, headers={"User-Agent": "VirtualBrainz-Telemetry/1.0"})
    with urllib.request.urlopen(req, timeout=12) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data.get("current", {}), int(data.get("utc_offset_seconds", 0))


def weather_icon_svg(kind: str, x: int, y: int, accent: str) -> str:
    if kind == "sun":
        return f"""<g transform="translate({x},{y})" stroke="{accent}" stroke-width="1.5" fill="none" stroke-linecap="round">
      <circle cx="10" cy="10" r="4"/>
      <line x1="10" y1="1.5" x2="10" y2="3.5"/>
      <line x1="10" y1="16.5" x2="10" y2="18.5"/>
      <line x1="1.5" y1="10" x2="3.5" y2="10"/>
      <line x1="16.5" y1="10" x2="18.5" y2="10"/>
      <line x1="4" y1="4" x2="5.4" y2="5.4"/>
      <line x1="14.6" y1="14.6" x2="16" y2="16"/>
      <line x1="16" y1="4" x2="14.6" y2="5.4"/>
      <line x1="5.4" y1="14.6" x2="4" y2="16"/>
    </g>"""
    if kind == "moon":
        return f"""<g transform="translate({x},{y})" stroke="{accent}" stroke-width="1.5" fill="none" stroke-linecap="round" stroke-linejoin="round">
      <path d="M15.5 12.8A6.5 6.5 0 0 1 7.2 4.5a6.5 6.5 0 1 0 8.3 8.3z"/>
    </g>"""
    if kind == "partly":
        return f"""<g transform="translate({x},{y})" stroke="{accent}" stroke-width="1.4" fill="none" stroke-linecap="round" stroke-linejoin="round">
      <circle cx="8" cy="7.5" r="3"/>
      <line x1="8" y1="2" x2="8" y2="3"/>
      <line x1="2.5" y1="7.5" x2="3.5" y2="7.5"/>
      <path d="M7.5 16.5h7.2a3.2 3.2 0 0 0 .3-6.4 4.2 4.2 0 0 0-8-1A2.8 2.8 0 0 0 7.5 16.5z" fill="#0b1120"/>
    </g>"""
    if kind == "rain":
        return f"""<g transform="translate({x},{y})" stroke="{accent}" stroke-width="1.4" fill="none" stroke-linecap="round" stroke-linejoin="round">
      <path d="M5.5 13h8.8a3 3 0 0 0 .3-6 4 4 0 0 0-7.7-1A2.7 2.7 0 0 0 5.5 13z"/>
      <line x1="7.5" y1="15.5" x2="6.5" y2="18"/>
      <line x1="11" y1="15.5" x2="10" y2="18"/>
      <line x1="14.5" y1="15.5" x2="13.5" y2="18"/>
    </g>"""
    if kind == "storm":
        return f"""<g transform="translate({x},{y})" stroke="{accent}" stroke-width="1.4" fill="none" stroke-linecap="round" stroke-linejoin="round">
      <path d="M5.5 12.5h8.8a3 3 0 0 0 .3-6 4 4 0 0 0-7.7-1A2.7 2.7 0 0 0 5.5 12.5z"/>
      <polyline points="11,13 8.5,16 11,16 9,19"/>
    </g>"""
    return f"""<g transform="translate({x},{y})" stroke="{accent}" stroke-width="1.4" fill="none" stroke-linecap="round" stroke-linejoin="round">
      <path d="M5.5 15h8.8a3.2 3.2 0 0 0 .3-6.4 4.2 4.2 0 0 0-8-1A2.8 2.8 0 0 0 5.5 15z"/>
    </g>"""


def build_svg() -> str:
    now_utc = datetime.now(timezone.utc)
    cards_svg = []
    card_w = 204
    gap = 12
    start_x = 24

    for idx, node in enumerate(NODES):
        x = start_x + idx * (card_w + gap)
        utc_offset_sec = 0
        try:
            current, utc_offset_sec = fetch_weather(node["lat"], node["lon"], node["tz"])
            temp = f"{round(current.get('temperature_2m', 0))}°C"
            hum = f"{int(current.get('relative_humidity_2m', 0))}%"
            wind = f"{round(current.get('wind_speed_10m', 0))} km/h"
            is_day = int(current.get("is_day", 1))
            w_desc, w_kind = wmo_info(int(current.get("weather_code", 0)), is_day)
        except Exception:
            temp = "--°C"
            hum = "--%"
            wind = "-- km/h"
            w_desc, w_kind = ("SYNC PENDING", "cloud")

        try:
            tz_obj = ZoneInfo(node["tz"])
        except ZoneInfoNotFoundError:
            tz_obj = timezone(timedelta(seconds=utc_offset_sec))

        local_dt = now_utc.astimezone(tz_obj)
        time_str = local_dt.strftime("%H:%M")
        date_str = local_dt.strftime("%a %d %b").upper()
        offset_raw = local_dt.strftime("%z")
        if offset_raw and len(offset_raw) >= 3:
            hrs = int(offset_raw[:3])
            offset_str = f"UTC{hrs:+d}" if hrs != 0 else "UTC+0"
        else:
            offset_str = "UTC"

        accent = "#38bdf8" if node["primary"] else "#94a3b8"
        border = "#38bdf8" if node["primary"] else "#1e293b"
        border_op = "0.55" if node["primary"] else "1"
        badge_bg = "#0f2438" if node["primary"] else "#0f172a"
        badge_tx = "#38bdf8" if node["primary"] else "#64748b"
        icon_svg = weather_icon_svg(w_kind, x + 166, 62, "#38bdf8" if node["primary"] else "#cbd5e1")

        cards_svg.append(f"""
  <!-- {node['city']} -->
  <g>
    <rect x="{x}" y="52" width="{card_w}" height="156" rx="8" fill="#0b1120" stroke="{border}" stroke-opacity="{border_op}" stroke-width="1.1"/>
    <rect x="{x + 14}" y="64" width="40" height="18" rx="4" fill="{badge_bg}"/>
    <text x="{x + 34}" y="76.5" text-anchor="middle" font-family="Consolas, 'Fira Code', monospace" font-size="10" font-weight="700" fill="{badge_tx}" letter-spacing="1">{node['code']}</text>
    <text x="{x + 62}" y="76.5" font-family="Consolas, 'Fira Code', monospace" font-size="10.5" fill="#94a3b8" letter-spacing="0.8">{node['city']}</text>
    {icon_svg}

    <text x="{x + 14}" y="122" font-family="'Segoe UI', -apple-system, sans-serif" font-size="31" font-weight="700" fill="#f8fafc" letter-spacing="1">{time_str}</text>
    <text x="{x + 14}" y="140" font-family="Consolas, 'Fira Code', monospace" font-size="10" fill="#64748b" letter-spacing="0.8">{date_str}  ·  {offset_str}</text>

    <line x1="{x + 14}" y1="154" x2="{x + card_w - 14}" y2="154" stroke="#1e293b" stroke-width="1"/>

    <text x="{x + 14}" y="176" font-family="'Segoe UI', -apple-system, sans-serif" font-size="17" font-weight="600" fill="{accent}">{temp}</text>
    <text x="{x + card_w - 14}" y="175" text-anchor="end" font-family="Consolas, 'Fira Code', monospace" font-size="9.5" fill="#cbd5e1">{w_desc}</text>

    <text x="{x + 14}" y="196" font-family="Consolas, 'Fira Code', monospace" font-size="9.5" fill="#64748b">HUM {hum}</text>
    <text x="{x + card_w - 14}" y="196" text-anchor="end" font-family="Consolas, 'Fira Code', monospace" font-size="9.5" fill="#64748b">WIND {wind}</text>
  </g>""")

    sync_str = now_utc.strftime("%Y-%m-%d %H:%M UTC")
    cards_joined = "\n".join(cards_svg)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 226" width="900" height="226" role="img" aria-label="Global Operations World Clock and Weather Telemetry">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#070b12"/>
      <stop offset="100%" stop-color="#0b1120"/>
    </linearGradient>
    <style>
      .liveDot {{ animation: live 3s ease-in-out infinite; }}
      @keyframes live {{
        0%, 100% {{ opacity: 0.45; }}
        50% {{ opacity: 1; }}
      }}
    </style>
  </defs>

  <rect x="1" y="1" width="898" height="224" rx="10" fill="url(#bg)" stroke="#1e293b" stroke-width="1.2"/>

  <!-- Top Bar -->
  <path d="M1 11 C1 5.5 5.5 1 11 1 L889 1 C894.5 1 899 5.5 899 11 L899 36 L1 36 Z" fill="#0f172a"/>
  <line x1="1" y1="36" x2="899" y2="36" stroke="#1e293b" stroke-width="1"/>

  <circle cx="22" cy="18.5" r="3.2" fill="#10b981" class="liveDot"/>
  <text x="34" y="22" font-family="Consolas, 'Fira Code', monospace" font-size="11" font-weight="600" fill="#cbd5e1" letter-spacing="1.2">
    GLOBAL TELEMETRY  ·  WORLD CLOCK &amp; METEOROLOGY
  </text>
  <text x="876" y="22" text-anchor="end" font-family="Consolas, 'Fira Code', monospace" font-size="10" fill="#64748b" letter-spacing="0.8">
    SYNC: {sync_str}
  </text>

  {cards_joined}
</svg>
"""


if __name__ == "__main__":
    out_path = Path(__file__).resolve().parent.parent / "assets" / "world-telemetry.svg"
    out_path.write_text(build_svg(), encoding="utf-8")
    print(f"Generated {out_path}")
