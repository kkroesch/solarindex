import requests
import json
from datetime import datetime, timezone
import math

# Config
SFI_URL = "https://services.swpc.noaa.gov/json/solar-cycle/observed-solar-cycle-indices.json"
KP_URL = "https://services.swpc.noaa.gov/products/noaa-planetary-k-index.json"
HEADERS = {'User-Agent': 'HamRadioDash/2.0'}

def get_data():
    # SFI & History
    r = requests.get(SFI_URL, headers=HEADERS).json()
    current_sfi = r[-1]['f10.7']
    history_sfi = [e['f10.7'] for e in r[-12:]] # Letzte 12 Monate
    
    # Kp
    rk = requests.get(KP_URL, headers=HEADERS).json()
    current_kp = float(rk[-1][1])
    return current_sfi, history_sfi, current_kp

def generate_sparkline(data, width, height):
    if not data: return ""
    mn, mx = min(data), max(data)
    rng = (mx - mn) if mx != mn else 1
    pts = []
    for i, v in enumerate(data):
        x = (i / (len(data) - 1)) * width
        y = height - ((v - mn) / rng) * height
        pts.append(f"{x},{y}")
    return " ".join(pts)

def get_band_status():
    # Einfache Logik basierend auf UTC Stunde
    hour = datetime.utcnow().hour
    # 1 = Offen, 0.5 = Übergang, 0 = Zu
    bands = {
        "10m": 1.0 if 8 <= hour <= 16 else 0.2,
        "20m": 1.0 if 6 <= hour <= 20 else 0.5,
        "40m": 1.0 if hour >= 18 or hour <= 6 else 0.3
    }
    return bands

def make_svg():
    sfi, sfi_hist, kp = get_data()
    bands = get_band_status()
    spark = generate_sparkline(sfi_hist, 100, 30)
    kp_color = "#00f5d4" if kp < 4 else "#fee440" if kp < 5 else "#f15bb5"
    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    
    svg = f"""
    <svg width="400" height="230" viewBox="0 0 400 230" xmlns="http://www.w3.org/2000/svg">
        <style>
            .base {{ font-family: 'Inter', sans-serif; fill: white; }}
            .label {{ font-size: 10px; fill: #666; font-weight: bold; text-transform: uppercase; letter-spacing: 1px; }}
            .val {{ font-size: 28px; font-weight: 900; }}
            .band-label {{ font-size: 9px; font-weight: bold; fill: #888; }}
            .timestamp {{ font-size: 8px; fill: #444; font-weight: bold; }}
        </style>
        <rect width="400" height="230" rx="20" fill="#0f0f0f"/>

        <text x="30" y="40" class="base label">Solar Flux</text>
        <text x="30" y="75" class="base val">{int(sfi)}</text>
        <text x="160" y="40" class="base label">Kp-Index</text>
        <text x="160" y="75" class="base val" fill="{kp_color}">{kp:.1f}</text>

        <g transform="translate(270, 45)">
            <polyline points="{spark}" fill="none" stroke="#00f5d4" stroke-width="2" />
            <text y="-5" class="base label" style="font-size:7px">12M Trend</text>
        </g>

        <text x="30" y="115" class="base label">Band Activity</text>
        {" ".join([f'''
            <text x="30" y="{140 + i*25}" class="base band-label">{b}</text>
            <rect x="70" y="{132 + i*25}" width="300" height="10" rx="5" fill="#222" />
            <rect x="70" y="{132 + i*25}" width="{int(v*300)}" height="10" rx="5" fill="#00f5d4" opacity="{v}"/>
        ''' for i, (b, v) in enumerate(bands.items())])}

        <text x="370" y="215" class="base timestamp" text-anchor="end">Data updated: {now_utc}</text>

        <circle cx="370" cy="30" r="15" fill="{kp_color}">
            <animate attributeName="opacity" values="1;0.4;1" dur="3s" repeatCount="indefinite" />
        </circle>
    </svg>
    """

    with open("/usr/share/caddy/static/solar_dashboard.svg", "w") as f:
        f.write(svg)

if __name__ == "__main__":
    make_svg()
