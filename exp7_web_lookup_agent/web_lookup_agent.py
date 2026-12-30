#!/usr/bin/env python3
"""
Web-Lookup Agent  (Exercise 7: API-Enabled Agent for External Automation)

Pipeline:
  1. Receive a natural-language query
  2. Decide which tool/API is needed (intent routing)
  3. Show the planned API call (keys masked) and ask for USER APPROVAL
  4. Call the public API safely (https only, host allow-list, timeout)
  5. Parse the JSON response into a structured result
  6. Display: RAW JSON  +  STRUCTURED RESULT  +  EXPLANATION

API keys are read from a .env file (same folder as this script):
    OPENWEATHER_API_KEY=...   -> OpenWeatherMap (weather)
    NEWS_API_KEY=...          -> NewsAPI.org (news headlines)
    NEWS_COUNTRY=in           -> country for headlines
If a key is missing, the agent falls back to a free keyless API
(Open-Meteo for weather, Hacker News for news).
The university tool (Hipo) never needs a key.

Usage:
  python web_lookup_agent.py                       # interactive mode
  python web_lookup_agent.py "weather in Guntur"
  python web_lookup_agent.py "latest news" --yes   # skip approval prompt
  python web_lookup_agent.py "weather in Guntur" --every 60 --times 3
"""

import argparse
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path
 
 
# ----------------------------------------------------------------------
# .env LOADING (no external package needed)
# ----------------------------------------------------------------------
def load_env(path=None):
    env_path = Path(path) if path else Path(__file__).resolve().parent / ".env"
    if not env_path.exists():
        return False
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))
    return True
 
 
def get_key(name):
    val = os.environ.get(name, "").strip()
    if not val or val.startswith("your_"):
        return None
    return val
 
 
# ----------------------------------------------------------------------
# SAFETY LAYER
# ----------------------------------------------------------------------
ALLOWED_HOSTS = {
    "api.openweathermap.org",
    "newsapi.org",
    "geocoding-api.open-meteo.com",
    "api.open-meteo.com",
    "hacker-news.firebaseio.com",
    "news.google.com",
    "universities.hipolabs.com",
}
TIMEOUT_SECONDS = 10
AUTO_APPROVE = False  # set to True when the user answers 'a' (always) at the prompt
 
 
def build_url(base, params=None):
    return base + ("?" + urllib.parse.urlencode(params) if params else "")
 
 
def mask(url):
    return re.sub(r"(appid|apiKey|apikey)=[^&]+", r"\1=***", url)
 
 
def safe_get_bytes(url):
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https":
        raise ValueError("Blocked: only https is allowed")
    if parsed.hostname not in ALLOWED_HOSTS:
        raise ValueError(f"Blocked: host '{parsed.hostname}' is not in the allow-list")
    req = urllib.request.Request(url, headers={"User-Agent": "WebLookupAgent/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_SECONDS) as resp:
            return resp.read()
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):
            raise PermissionError("API key rejected or not active yet.")
        if e.code == 404:
            raise LookupError("Nothing found for that query (404).")
        if e.code == 429:
            raise PermissionError("API rate limit reached.")
        raise
 
 
def safe_get_json(url):
    return json.loads(safe_get_bytes(url).decode("utf-8"))


# ----------------------------------------------------------------------
# TOOL 1: WEATHER
#   Step A: find coordinates of the place (geocoding, tolerant of typos
#           and small towns)
#   Step B: fetch current weather for those coordinates
# ----------------------------------------------------------------------
WMO_CODES = {
    0: "clear sky", 1: "mainly clear", 2: "partly cloudy", 3: "overcast",
    45: "fog", 51: "light drizzle", 53: "moderate drizzle", 55: "dense drizzle",
    61: "light rain", 63: "moderate rain", 65: "heavy rain", 71: "light snow",
    73: "moderate snow", 75: "heavy snow", 80: "rain showers", 95: "thunderstorm",
}
 
 
def _name_candidates(place):
    """The typed name first, then versions with 1-3 trailing letters removed (typo help)."""
    cands = [place]
    for cut in (1, 2, 3):
        if len(place) - cut >= 4:
            cands.append(place[:-cut])
    return cands
 
 
def geocode(place):
    """Return (location_dict, matched_name, raw_geo_json). Raises LookupError if not found."""
    key = get_key("OPENWEATHER_API_KEY")
    for cand in _name_candidates(place):
        if key:
            try:
                res = safe_get_json(build_url("https://api.openweathermap.org/geo/1.0/direct",
                                              {"q": cand, "limit": 1, "appid": key}))
                if res:
                    r = res[0]
                    loc = {"name": r["name"], "region": r.get("state", ""),
                           "country": r.get("country", ""), "lat": r["lat"], "lon": r["lon"]}
                    return loc, cand, res
            except (LookupError, PermissionError, urllib.error.URLError):
                pass  # fall through to Open-Meteo geocoding
        res = safe_get_json(build_url("https://geocoding-api.open-meteo.com/v1/search",
                                      {"name": cand, "count": 1}))
        if res.get("results"):
            r = res["results"][0]
            loc = {"name": r["name"], "region": r.get("admin1", ""),
                   "country": r.get("country", ""), "lat": r["latitude"], "lon": r["longitude"]}
            return loc, cand, res
    raise LookupError(f"Could not find any place called '{place}'.")
 
 
def _owm_weather_url(lat, lon):
    return build_url("https://api.openweathermap.org/data/2.5/weather",
                     {"lat": lat, "lon": lon, "units": "metric",
                      "appid": get_key("OPENWEATHER_API_KEY")})
 
 
def weather_plan(place):
    plan = ["[Step 1: find place] "
            + (mask(build_url("https://api.openweathermap.org/geo/1.0/direct",
                              {"q": place, "limit": 1, "appid": get_key("OPENWEATHER_API_KEY")}))
               if get_key("OPENWEATHER_API_KEY")
               else build_url("https://geocoding-api.open-meteo.com/v1/search", {"name": place}))]
    if get_key("OPENWEATHER_API_KEY"):
        plan.append("[Step 2: weather] https://api.openweathermap.org/data/2.5/weather"
                    "?lat=<lat>&lon=<lon>&units=metric&appid=***")
    else:
        plan.append("[Step 2: weather] https://api.open-meteo.com/v1/forecast?latitude=<lat>&longitude=<lon>&current=...")
    return plan
 
 
def weather_run(place):
    loc, matched, geo_raw = geocode(place)
    where = ", ".join(p for p in (loc["name"], loc["region"], loc["country"]) if p)
    note = None if matched.lower() == place.lower() else \
        f"You typed '{place}'; the closest match found was '{loc['name']}'."
 
    if get_key("OPENWEATHER_API_KEY"):
        try:
            raw = safe_get_json(_owm_weather_url(loc["lat"], loc["lon"]))
            structured = {
                "source": "OpenWeatherMap",
                "location": where,
                "temperature": f"{raw['main']['temp']} °C",
                "feels_like": f"{raw['main']['feels_like']} °C",
                "humidity": f"{raw['main']['humidity']} %",
                "wind_speed": f"{raw['wind']['speed']} m/s",
                "condition": raw["weather"][0]["description"],
            }
            if note:
                structured["note"] = note
            explanation = (
                f"Right now in {where} it is {structured['temperature']} "
                f"(feels like {structured['feels_like']}) with {structured['condition']}. "
                f"Humidity is {structured['humidity']} and wind speed is {structured['wind_speed']}."
            )
            return {"geocoding": geo_raw, "weather": raw}, structured, explanation
        except PermissionError:
            print("[info] OpenWeather key not accepted (new keys can take a while to activate). "
                  "Using Open-Meteo instead.")
 
    fc = safe_get_json(build_url("https://api.open-meteo.com/v1/forecast", {
        "latitude": loc["lat"], "longitude": loc["lon"],
        "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code"}))
    cur = fc["current"]
    structured = {
        "source": "Open-Meteo (no key)",
        "location": where,
        "temperature": f"{cur['temperature_2m']} °C",
        "humidity": f"{cur['relative_humidity_2m']} %",
        "wind_speed": f"{cur['wind_speed_10m']} km/h",
        "condition": WMO_CODES.get(cur["weather_code"], f"code {cur['weather_code']}"),
    }
    if note:
        structured["note"] = note
    explanation = (
        f"Right now in {where} it is {structured['temperature']} "
        f"with {structured['condition']}. Humidity is {structured['humidity']} "
        f"and wind speed is {structured['wind_speed']}."
    )
    return {"geocoding": geo_raw, "forecast": fc}, structured, explanation
 
 
# ----------------------------------------------------------------------
# TOOL 2: NEWS  (NewsAPI if configured, else Google News RSS)
# ----------------------------------------------------------------------
def _news_topic(query):
    if not query:
        return ""
    topic = re.sub(
        r"\b(?:what(?:'s| is| are)?|tell me|show me|give me|latest|recent|current|"
        r"breaking|top|the|news|headlines?|stories|information|updates?|please|"
        r"today|now|about|regarding|related to|on|for|in)\b",
        " ",
        query.lower(),
    )
    topic = re.sub(r"[^\w\s'-]", " ", topic, flags=re.UNICODE)
    return " ".join(topic.split())
 
 
def _newsapi_url(topic):
    params = {"pageSize": 5, "apiKey": get_key("NEWS_API_KEY")}
    if topic:
        params.update({"q": topic, "sortBy": "publishedAt"})
        endpoint = "https://newsapi.org/v2/everything"
    else:
        params["country"] = os.environ.get("NEWS_COUNTRY", "in")
        endpoint = "https://newsapi.org/v2/top-headlines"
    return build_url(endpoint, params)


def _google_news_url(topic):
    country = os.environ.get("NEWS_COUNTRY", "in").strip().lower()
    if not re.fullmatch(r"[a-z]{2}", country):
        country = "in"
    language = os.environ.get("NEWS_LANGUAGE", "en").strip().lower()
    if not re.fullmatch(r"[a-z]{2}", language):
        language = "en"
    search = f"{topic} news" if topic else "latest news"
    return build_url("https://news.google.com/rss/search", {
        "q": search,
        "hl": f"{language}-{country.upper()}",
        "gl": country.upper(),
        "ceid": f"{country.upper()}:{language}",
    })


def news_plan(arg):
    topic = _news_topic(arg)
    if get_key("NEWS_API_KEY"):
        return ["[NewsAPI] " + mask(_newsapi_url(topic))]
    return ["[Google News RSS, no key required] " + _google_news_url(topic)]
 
 
def news_run(arg):
    topic = _news_topic(arg)
    if get_key("NEWS_API_KEY"):
        try:
            raw = safe_get_json(_newsapi_url(topic))
            if raw.get("status") != "ok":
                raise ValueError(raw.get("message", "NewsAPI returned an error"))
            arts = raw.get("articles", [])
            if not arts:
                raise LookupError("No headlines returned for that country.")
            structured = [
                {"rank": i + 1, "title": a.get("title"), "source": (a.get("source") or {}).get("name"),
                 "published": a.get("publishedAt"), "url": a.get("url")}
                for i, a in enumerate(arts)
            ]
            return raw, structured, _news_explanation(structured, topic)
        except (PermissionError, LookupError, urllib.error.URLError, TimeoutError,
                ValueError, KeyError):
            print("[info] NewsAPI unavailable; using Google News RSS instead.")

    url = _google_news_url(topic)
    root = ET.fromstring(safe_get_bytes(url))
    items = root.findall("./channel/item")[:5]
    structured = []
    for rank, item in enumerate(items, start=1):
        source = item.findtext("source")
        structured.append({
            "rank": rank,
            "title": item.findtext("title", default="Untitled"),
            "source": source or "Google News",
            "published": item.findtext("pubDate"),
            "url": item.findtext("link"),
        })
    if not structured:
        raise LookupError("No news articles matched that query.")
    raw = {"source": "Google News RSS", "query": topic or "latest news",
           "articles": [ET.tostring(item, encoding="unicode") for item in items]}
    return raw, structured, _news_explanation(structured, topic)


def _news_explanation(articles, topic):
    description = f" about {topic}" if topic else ""
    explanation = (
        f"Here are {len(articles)} recent news headlines{description}. "
        f"The first is \"{articles[0]['title']}\" from {articles[0]['source']}."
    )
    return explanation
 
 
# ----------------------------------------------------------------------
# TOOL 3: UNIVERSITY DATABASE  (Hipo, no key)
# ----------------------------------------------------------------------
def uni_plan(arg):
    return [build_url("https://universities.hipolabs.com/search", arg)]
 
 
def uni_run(arg, limit=5):
    data = safe_get_json(build_url("https://universities.hipolabs.com/search", arg))
    if not data:
        raise LookupError("No universities matched that query.")
    structured = [
        {"name": u["name"], "country": u["country"],
         "website": (u.get("web_pages") or ["-"])[0],
         "state": u.get("state-province")}
        for u in data[:limit]
    ]
    explanation = (
        f"Found {len(data)} matching universities; showing the first {len(structured)}. "
        f"For example, {structured[0]['name']} ({structured[0]['country']}) "
        f"- website: {structured[0]['website']}."
    )
    return data[:limit], structured, explanation
 
 
# ----------------------------------------------------------------------
# AGENT: intent routing (asks follow-up questions when details are missing)
# ----------------------------------------------------------------------
def route(query):
    q = query.lower().strip()
 
    if re.search(r"\b(weather|temperature|forecast|rain|climate)\b", q):
        m = re.search(r"\b(?:in|for|at|of)\s+([a-z .,'-]+?)(?:\s+(?:today|now|tomorrow))?\s*[?.!]*$", q)
        place = m.group(1).strip() if m else ""
        while not place:
            place = input("Which city? > ").strip()
        return "weather", place, weather_plan, weather_run
 
    if re.search(r"\b(news|headlines?|current affairs|breaking news|top stories)\b", q):
        return "news", query, news_plan, news_run
 
    if re.search(r"\b(universit(y|ies)|college|colleges)\b", q):
        m = re.search(r"\b(?:in|of|from)\s+([a-z .'-]+?)\s*[?.!]*$", q)
        if m:
            arg = {"country": m.group(1).title()}
        else:
            m = re.search(r"(?:named|called|name)\s+([a-z .'-]+?)\s*[?.!]*$", q)
            if m:
                arg = {"name": m.group(1)}
            else:
                country = input("Which country? > ").strip()
                arg = {"country": country.title()}
        return "university", arg, uni_plan, uni_run
 
    return None
 
 
def ask_approval(tool, plan):
    global AUTO_APPROVE
    if AUTO_APPROVE:
        return True
    print("\n[SAFETY] The agent wants to call external API(s):")
    print(f"  Tool : {tool}")
    for u in plan:
        print(f"  URL  : {u}")
    print("  Only read-only HTTPS GET requests to allow-listed hosts. API keys are hidden.")
    ans = input("Approve execution? [y = yes / N = no / a = always approve this session] > ").strip().lower()
    if ans in ("a", "always"):
        AUTO_APPROVE = True
        return True
    return ans in ("y", "yes")
 
 
def show_results(raw, structured, explanation):
    line = "=" * 70
    print(f"\n{line}\nRAW OUTPUT (JSON from API)\n{line}")
    raw_text = json.dumps(raw, indent=2, ensure_ascii=False)
    print(raw_text if len(raw_text) < 2500 else raw_text[:2500] + "\n... (truncated)")
    print(f"\n{line}\nSTRUCTURED RESULT (parsed)\n{line}")
    print(json.dumps(structured, indent=2, ensure_ascii=False))
    print(f"\n{line}\nEXPLANATION\n{line}\n{explanation}\n{line}")
 
 
def handle_query(query, auto_yes=False):
    decision = route(query)
    if decision is None:
        print("Sorry, I can only handle weather, news headlines, or university lookups.\n"
              "Try: 'weather in Hyderabad', 'latest news', 'universities in India'.")
        return
    tool, arg, plan_fn, run_fn = decision
 
    approved = auto_yes or ask_approval(tool, plan_fn(arg))
    if not approved:
        print("Execution cancelled by user. No API call was made.")
        return
 
    retries = 0
    while True:
        try:
            raw, structured, explanation = run_fn(arg)
            break
        except LookupError as e:
            print(f"Not found: {e}")
            if tool == "weather" and retries < 3:
                retries += 1
                new_place = input("Enter the city name again (or press Enter to skip) > ").strip()
                if not new_place:
                    return
                arg = new_place
                continue
            return
        except (urllib.error.URLError, TimeoutError) as e:
            print(f"Network/API error: {e}")
            return
        except (ValueError, KeyError, PermissionError) as e:
            print(f"Could not complete request: {e}")
            return
        except ET.ParseError as e:
            print(f"Could not parse the news response: {e}")
            return
 
    show_results(raw, structured, explanation)
 
 
def interactive_loop():
    print("\nWeb-Lookup Agent is ready. Ask me about:")
    print("  - weather   e.g. 'weather in Tadepalligudem'")
    print("  - news      e.g. 'latest news'")
    print("  - university e.g. 'universities in India'")
    print("Type 'exit' to quit.")
    while True:
        try:
            q = input("\nWhat do you want to know? > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break
        if q.lower() in ("exit", "quit", "q"):
            print("Goodbye!")
            break
        if not q:
            continue
        handle_query(q)
 
 
def main():
    found = load_env()
    ap = argparse.ArgumentParser(description="Web-Lookup Agent")
    ap.add_argument("query", nargs="?", help="e.g. 'weather in Guntur'")
    ap.add_argument("--yes", action="store_true", help="skip the approval prompt")
    ap.add_argument("--once", action="store_true", help="run the given query once and exit")
    ap.add_argument("--every", type=int, help="repeat the query every N seconds (scheduler)")
    ap.add_argument("--times", type=int, default=3, help="number of scheduled runs")
    args = ap.parse_args()
 
    if not found:
        print("[info] No .env file found - using free keyless APIs.")
    else:
        print(f"[info] .env loaded | OpenWeather key: {'yes' if get_key('OPENWEATHER_API_KEY') else 'no'}"
              f" | News key: {'yes' if get_key('NEWS_API_KEY') else 'no'}")
 
    if args.query:
        if args.every:
            for i in range(args.times):
                print(f"\n[Scheduled run {i + 1}/{args.times} at {datetime.now():%H:%M:%S}]")
                handle_query(args.query, auto_yes=(args.yes or i > 0))
                if i < args.times - 1:
                    time.sleep(args.every)
            return
        handle_query(args.query, auto_yes=args.yes)
        if args.once:
            return
 
    interactive_loop()
 
 
if __name__ == "__main__":
    main()