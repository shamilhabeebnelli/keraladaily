#!/usr/bin/env python3
import datetime
import json
import os
import re
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "api", "v1")
ua = {"User-Agent": "denelli-api builder (github.com/shamilhabeebnelli/keraladaily)"}
ist = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
now = datetime.datetime.now(ist).strftime("%Y-%m-%d %H:%M:%S IST")

districts = [
    ("Thiruvananthapuram", 8.5241, 76.9366),
    ("Kollam", 8.8932, 76.6141),
    ("Pathanamthitta", 9.2648, 76.7870),
    ("Alappuzha", 9.4981, 76.3388),
    ("Kottayam", 9.5916, 76.5222),
    ("Idukki", 9.8497, 76.9683),
    ("Ernakulam", 9.9312, 76.2673),
    ("Thrissur", 10.5276, 76.2144),
    ("Palakkad", 10.7867, 76.6548),
    ("Malappuram", 11.0510, 76.0711),
    ("Kozhikode", 11.2588, 75.7804),
    ("Wayanad", 11.6854, 76.1320),
    ("Kannur", 11.8745, 75.3704),
    ("Kasaragod", 12.4996, 74.9869),
]

towns = [
    "Kozhikode", "Malappuram", "Kochi", "Thiruvananthapuram",
    "Thrissur", "Kannur", "Palakkad", "Kollam",
]

currencies = ["USD", "EUR", "GBP", "AED", "SAR", "QAR", "KWD", "BHD",
              "OMR", "JPY", "CNY", "AUD", "CAD", "SGD", "MYR", "THB",
              "CHF", "ZAR", "PKR", "BDT", "LKR", "NPR"]

wmo = {0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
       45: "Fog", 48: "Icy fog", 51: "Light drizzle", 53: "Drizzle",
       55: "Heavy drizzle", 61: "Light rain", 63: "Rain", 65: "Heavy rain",
       80: "Light showers", 81: "Showers", 82: "Heavy showers",
       95: "Thunderstorm", 96: "Thunderstorm with hail",
       99: "Thunderstorm with heavy hail"}


def get(url, headers=None, timeout=25):
    last = None
    for wait in (0, 3, 8):
        time.sleep(wait)
        try:
            req = urllib.request.Request(url, headers=headers or ua)
            with urllib.request.urlopen(req, timeout=timeout) as res:
                return res.read()
        except Exception as exc:
            last = exc
    raise last


def fetch(url, timeout=25):
    return json.loads(get(url, timeout=timeout).decode("utf-8"))


def weather():
    lats = ",".join(str(d[1]) for d in districts)
    lons = ",".join(str(d[2]) for d in districts)
    url = ("https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s"
           "&current=temperature_2m,relative_humidity_2m,weather_code,wind_speed_10m"
           "&daily=temperature_2m_max,temperature_2m_min,precipitation_probability_max"
           "&timezone=Asia%%2FKolkata&forecast_days=3" % (lats, lons))
    rows = fetch(url)
    if isinstance(rows, dict):
        rows = [rows]
    data = []
    for (name, lat, lon), row in zip(districts, rows):
        cur = row.get("current", {})
        daily = row.get("daily", {})
        forecast = []
        for i, day in enumerate(daily.get("time", [])):
            forecast.append({
                "date": day,
                "temp_max_c": daily["temperature_2m_max"][i],
                "temp_min_c": daily["temperature_2m_min"][i],
                "rain_chance_pct": daily["precipitation_probability_max"][i],
            })
        data.append({
            "district": name, "latitude": lat, "longitude": lon,
            "temperature_c": cur.get("temperature_2m"),
            "humidity_pct": cur.get("relative_humidity_2m"),
            "wind_kmh": cur.get("wind_speed_10m"),
            "condition": wmo.get(cur.get("weather_code"), "Unknown"),
            "forecast": forecast,
        })
    return data, "Open-Meteo (open-meteo.com), CC-BY 4.0"


def prayer():
    keep = ["Fajr", "Sunrise", "Dhuhr", "Asr", "Maghrib", "Isha"]
    data = []
    for town in towns:
        url = ("https://api.aladhan.com/v1/timingsByCity?city=%s&country=India&method=1"
               % urllib.request.quote(town))
        res = fetch(url)
        d = res.get("data", {})
        timings = {}
        for k in keep:
            v = d.get("timings", {}).get(k)
            timings[k] = v.split(" ")[0] if isinstance(v, str) else v
        data.append({
            "town": town,
            "date": d.get("date", {}).get("readable"),
            "hijri": d.get("date", {}).get("hijri", {}).get("date"),
            "timings": timings,
        })
    return data, "Aladhan (aladhan.com), method: Univ. of Islamic Sciences, Karachi"


def currency():
    res = fetch("https://open.er-api.com/v6/latest/INR")
    rates = res.get("rates", {})
    out = {}
    for code in currencies:
        if code in rates:
            out[code] = {
                "one_inr_buys": rates[code],
                "one_unit_in_inr": round(1.0 / rates[code], 4),
            }
    return {
        "base": "INR",
        "source_date": res.get("time_last_update_utc"),
        "rates": out,
    }, "open.er-api.com (free tier, daily)"


akgsma_url = "https://www.akgsma.com/"


def akgsma_rate(html, label):
    m = re.search(label + r"[^<]*?-\s*(?:&#8377;|\u20b9)\s*(\d+)", html)
    return int(m.group(1)) if m else None


def metals():
    html = get(akgsma_url, {"User-Agent": "Mozilla/5.0 keraladaily"}).decode("utf-8", "ignore")
    g22 = akgsma_rate(html, r"22K916 \(1gm\)")
    g18 = akgsma_rate(html, r"18K750 \(1gm\)")
    silver = akgsma_rate(html, r"Silver \(1gm\)")
    day = re.search(r"Today's Rate \((\d\d/\d\d/\d{4})\)", html)
    if not g22 or not g18 or not silver:
        raise ValueError("akgsma page changed")
    g24 = g22 * 24 / 22
    return {
        "unit": "INR",
        "rate_date": day.group(1) if day else None,
        "gold": {
            "per_gram_24k": round(g24),
            "per_gram_22k": g22,
            "per_gram_18k": g18,
            "per_pavan_22k_8g": g22 * 8,
            "per_pavan_18k_8g": g18 * 8,
            "per_10g_24k": round(g24 * 10),
            "per_10g_22k": g22 * 10,
            "per_10g_18k": g18 * 10,
        },
        "silver": {
            "per_gram": silver,
            "per_kg": silver * 1000,
        },
        "basis": ("Kerala board rate from AKGSMA (All Kerala Gold and Silver Merchants "
                  "Association), same for every district. AKGSMA lists 22K and 18K, "
                  "24K is worked out from the 22K rate. Rates are before GST and making charges."),
    }, "AKGSMA (akgsma.com) Kerala board rate"


feed_url = "https://www.thehindu.com/news/national/kerala/feeder/default.rss"


def news():
    root = ET.fromstring(get(feed_url, {"User-Agent": "Mozilla/5.0 keraladaily"}))
    items = []
    for it in root.iter("item"):
        title = (it.findtext("title") or "").strip()
        link = (it.findtext("link") or "").strip()
        if not title or not link:
            continue
        published = None
        raw = it.findtext("pubDate")
        if raw:
            try:
                published = parsedate_to_datetime(raw.strip()).astimezone(ist).isoformat()
            except Exception:
                published = raw.strip()
        items.append({"title": title, "link": link, "published": published,
                      "source": "The Hindu"})
        if len(items) == 20:
            break
    if not items:
        raise ValueError("empty feed")
    return items, "The Hindu Kerala RSS (thehindu.com), headlines and links only"


endpoints = [
    ("weather/kerala", weather,
     "Current weather and 3-day forecast for all 14 Kerala districts"),
    ("prayer-times/kerala", prayer,
     "Daily prayer times for 8 Kerala towns"),
    ("currency/inr", currency,
     "Indian Rupee exchange rates for 22 major currencies"),
    ("news/kerala", news,
     "Latest 20 Kerala headlines from The Hindu RSS, with links back to the source"),
    ("metals/india", metals,
     "Kerala gold and silver board rates in INR from AKGSMA, per gram, per pavan and per 10g"),
]


def main():
    os.makedirs(root, exist_ok=True)
    manifest = {
        "name": "keraladaily",
        "base_url": "https://keralafortune.denelli.in/api/v1/",
        "generated_at": now,
        "endpoints": {},
    }
    for path, builder, desc in endpoints:
        rel = os.path.join(root, *path.split("/")) + ".json"
        os.makedirs(os.path.dirname(rel), exist_ok=True)
        status = "ok"
        try:
            data, source = builder()
            count = len(data if not isinstance(data, dict) else data.get("rates", data))
            payload = {
                "endpoint": path,
                "description": desc,
                "generated_at": now,
                "source": source,
                "count": count,
                "data": data,
            }
            with open(rel, "w", encoding="utf-8") as fh:
                json.dump(payload, fh, ensure_ascii=False, indent=1)
            print("built", path, count)
        except Exception as exc:
            status = "stale"
            count = None
            if os.path.exists(rel):
                try:
                    with open(rel, encoding="utf-8") as fh:
                        count = json.load(fh).get("count")
                except Exception:
                    pass
            print("FAILED", path, repr(exc))
        manifest["endpoints"][path] = {
            "url": manifest["base_url"] + path + ".json",
            "description": desc,
            "status": status,
            "count": count,
        }
    with open(os.path.join(root, "index.json"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=1)
    print("manifest written")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("build problem", repr(exc))
    sys.exit(0)
