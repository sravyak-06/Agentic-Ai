# Web-Lookup Agent
Exercise 7: API-Enabled Agent for External Automation

An agent that takes a natural-language query, calls a public API (after user approval),
parses the JSON response, and prints the RAW output, a STRUCTURED result, and a short EXPLANATION.

## Supported queries
| Query example            | API used (with key in .env)  | Fallback (no key)   |
|--------------------------|------------------------------|---------------------|
| weather in Guntur        | OpenWeatherMap               | Open-Meteo          |
| latest news              | NewsAPI.org (if configured)  | Google News RSS     |
| universities in India    | Hipo Universities (no key)   | -                   |

## Setup
1. Python 3.8+ is required. No extra packages are needed.
2. Open `.env` and replace the placeholders with your real keys:
   ```
   OPENWEATHER_API_KEY=your_key
   NEWS_API_KEY=your_key
   NEWS_COUNTRY=in
   ```
   Weather and news work without keys. These keys enable the optional OpenWeatherMap and NewsAPI integrations.
3. Never share or commit your real `.env` (it is listed in `.gitignore`).
   Share `.env.example` instead.

## Run
```
python web_lookup_agent.py                        # interactive mode
python web_lookup_agent.py "weather in Guntur"
python web_lookup_agent.py "latest news" --yes    # skip approval prompt
python web_lookup_agent.py "universities in India"
python web_lookup_agent.py "weather in Guntur" --every 60 --times 3   # scheduling
```

## Topics covered
- API calls from an agent (`safe_get_json`)
- JSON response parsing (`*_run` functions)
- Scheduling simple actions (`--every`, `--times`)
- Safety: HTTPS only, host allow-list, timeout, read-only GET, keys masked on screen
- User approval before execution (`ask_approval`)
- API keys kept in a `.env` file
- External knowledge sources: weather, news, university database
- News searches use Google News RSS when NewsAPI is not configured or unavailable; queries such as `news about Andhra Pradesh` are supported.

## Sample output (illustrative)
```
[info] .env loaded | OpenWeather key: yes | News key: yes

[SAFETY] The agent wants to call external API(s):
  Tool : weather
  URL  : [OpenWeatherMap] https://api.openweathermap.org/data/2.5/weather?q=guntur&units=metric&appid=***
Approve execution? [y/N] > y

RAW OUTPUT (JSON from API)
{ "name": "Guntur", "sys": {"country": "IN"}, "main": {"temp": 30.4, "feels_like": 34.1, "humidity": 62},
  "wind": {"speed": 2.7}, "weather": [{"description": "scattered clouds"}] }

STRUCTURED RESULT (parsed)
{ "source": "OpenWeatherMap", "location": "Guntur, IN", "temperature": "30.4 °C",
  "feels_like": "34.1 °C", "humidity": "62 %", "wind_speed": "2.7 m/s", "condition": "scattered clouds" }

EXPLANATION
Right now in Guntur, IN it is 30.4 °C (feels like 34.1 °C) with scattered clouds.
Humidity is 62 % and wind speed is 2.7 m/s.
```
