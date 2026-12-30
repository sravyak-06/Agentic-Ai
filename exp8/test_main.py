import urllib.error

from fastapi.testclient import TestClient

from exp8 import main


client = TestClient(main.app)


def test_weather_question_routes_and_returns_evaluation(monkeypatch):
    def fake_weather(city):
        assert city == "Hyderabad"
        return (
            {},
            {
                "source": "Open-Meteo",
                "location": "Hyderabad, India",
                "temperature": "30 °C",
            },
            "It is 30 °C in Hyderabad.",
        )

    monkeypatch.setattr(main, "weather_run", fake_weather)
    response = client.post("/query", json={"question": "weather in Hyderabad"})

    assert response.status_code == 200
    result = response.json()
    assert result["success"] is True
    assert result["intent"] == "weather"
    assert "Hyderabad" in result["answer"]
    assert result["data"]["temperature"] == "30 °C"
    assert result["evaluation"]["relevance_score"] == 1.0
    assert result["evaluation"]["accuracy_score"] is None
    assert result["evaluation"]["latency_ms"] >= 0


def test_weather_can_be_queried_from_browser_address_bar(monkeypatch):
    monkeypatch.setattr(
        main,
        "weather_run",
        lambda city: ({}, {"temperature": "28 °C"}, f"Weather in {city}: 28 °C."),
    )

    response = client.get("/query", params={"question": "weather in Hyderabad"})

    assert response.status_code == 200
    assert response.json()["success"] is True
    assert "28 °C" in response.json()["answer"]


def test_news_question_routes_to_news_agent(monkeypatch):
    def fake_news(question):
        assert question == "latest news about cricket"
        return (
            {},
            [{"title": "Example", "source": "Example News"}],
            "Found one recent headline about cricket.",
        )

    monkeypatch.setattr(main, "news_run", fake_news)
    response = client.post("/query", json={"question": "latest news about cricket"})

    assert response.status_code == 200
    result = response.json()
    assert result["success"] is True
    assert result["intent"] == "news"
    assert result["data"][0]["title"] == "Example"


def test_university_question_routes_to_university_agent(monkeypatch):
    def fake_universities(query):
        assert query == {"country": "India"}
        return ({}, [{"name": "Example University", "country": "India"}], "Found one university.")

    monkeypatch.setattr(main, "uni_run", fake_universities)
    response = client.post("/query", json={"question": "universities in India"})

    assert response.status_code == 200
    result = response.json()
    assert result["success"] is True
    assert result["intent"] == "university"
    assert result["data"][0]["name"] == "Example University"


def test_missing_weather_location_returns_guidance_without_calling_agent(monkeypatch):
    def unexpected_call(_):
        raise AssertionError("The lookup must not run without a location.")

    monkeypatch.setattr(main, "weather_run", unexpected_call)
    response = client.post("/query", json={"question": "weather"})

    assert response.status_code == 200
    result = response.json()
    assert result["success"] is False
    assert result["intent"] == "weather"
    assert "include a location" in result["answer"]


def test_unsupported_question_returns_guidance():
    response = client.post("/query", json={"question": "tell me a joke"})

    assert response.status_code == 200
    result = response.json()
    assert result["success"] is False
    assert result["intent"] == "unsupported"
    assert result["evaluation"]["relevance_score"] == 0.0


def test_upstream_error_returns_structured_error_without_details(monkeypatch):
    def failing_weather(_):
        raise urllib.error.URLError("private upstream detail")

    monkeypatch.setattr(main, "weather_run", failing_weather)

    response = client.post("/query", json={"question": "weather in Hyderabad"})

    assert response.status_code == 502
    result = response.json()
    assert result["success"] is False
    assert result["data"] == {"error": "upstream_service_error"}
    assert "private upstream detail" not in response.text


def test_health_endpoint():
    assert client.get("/health").json() == {"status": "ok"}


def test_home_page_lists_available_endpoints():
    response = client.get("/")

    assert response.status_code == 200
    result = response.json()
    assert result["message"] == "Agent API is running."
    assert result["endpoints"]["query_in_browser"].startswith("/query?")
