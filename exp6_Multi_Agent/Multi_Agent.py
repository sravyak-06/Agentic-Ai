import os
from pathlib import Path
from dotenv import load_dotenv
from groq import Groq

# Load API key from the .env file
load_dotenv(Path(__file__).parent / ".env")

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError(
        "GROQ_API_KEY not found. Add it to your .env file."
    )

# Initialize Groq client
client = Groq(api_key=api_key)

# Use the same model for both agents
MODEL = "openai/gpt-oss-20b"


# Agent 1: Research Agent
def research_agent(topic: str) -> str:
    print(f"\n[Research Agent] Gathering points on: {topic}")

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a Research Agent. "
                    "Given a topic, generate 4-6 concise and "
                    "relevant bullet points covering its key aspects. "
                    "Use simple English. Return only bullet points, "
                    "one per line, starting with '- '."
                ),
            },
            {
                "role": "user",
                "content": topic,
            },
        ],
        temperature=0.3,
    )

    bullets = response.choices[0].message.content

    if not bullets:
        raise ValueError("Research Agent returned an empty response.")

    bullets = bullets.strip()

    print("\n[Research Agent] Output:")
    print(bullets)

    return bullets


# Agent 2: Refiner Agent
def refiner_agent(bullets: str, topic: str) -> str:
    print("\n[Refiner Agent] Turning points into an explanation")

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a Refiner Agent. "
                    "Convert the supplied research bullet points "
                    "into a clear, well-structured explanation "
                    "of 3-5 sentences in simple English. "
                    "Include a suitable heading. "
                    "Do not use bullet points. "
                    "Preserve the important information and "
                    "do not invent unsupported facts."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Topic: {topic}\n\n"
                    f"Research bullet points:\n{bullets}"
                ),
            },
        ],
        temperature=0.3,
    )

    explanation = response.choices[0].message.content

    if not explanation:
        raise ValueError("Refiner Agent returned an empty response.")

    explanation = explanation.strip()

    print("\n[Refiner Agent] Output:")
    print(explanation)

    return explanation


# Pipeline: Connect both agents
def run_pipeline(topic: str) -> str:
    print(f"\n[Observe] Topic: {topic}")

    # Agent 1 generates bullet points
    bullets = research_agent(topic)

    # Agent 2 receives Agent 1's output
    final_explanation = refiner_agent(bullets, topic)

    # Deliver the final answer
    print("\n[Act] Final delivered explanation:")
    print(final_explanation)

    return final_explanation


# Main program
def main():
    print("Multi-Agent Collaboration Pipeline")
    print("Research Agent -> Refiner Agent")
    print("Type 'exit' to quit.\n")

    while True:
        topic = input("Enter a topic to explain: ").strip()

        if topic.lower() == "exit":
            print("Goodbye!")
            break

        if not topic:
            print("Please enter a valid topic.")
            continue

        try:
            run_pipeline(topic)

        except Exception as e:
            print(f"\nError: {e}")
            print(
                "Check your API key, model availability, "
                "internet connection, and API limits."
            )


if __name__ == "__main__":
    main()