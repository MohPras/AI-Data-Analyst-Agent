
from app.agents.data_analyst import create_data_analyst_agent


def main():
    print("=" * 50)
    print("DataPilot AI - Data Analyst Agent")
    print("Ketik 'exit' untuk keluar.")
    print("=" * 50)

    agent = create_data_analyst_agent()

    while True:
        prompt = input("\nYou: ").strip()

        if prompt.lower() in ["exit", "quit"]:
            print("Sampai jumpa!")
            break

        if not prompt:
            continue

        try:
            response = agent.invoke(
                {
                    "messages": [
                        {
                            "role": "user",
                            "content": prompt,
                        }
                    ]
                }
            )

            print("\n=== Tool Execution ===")

            for message in response["messages"]:
                if getattr(message, "tool_calls", None):
                    for call in message.tool_calls:
                        print(f"Tool: {call['name']}")
                        print(f"Input: {call['args']}")

                if message.type == "tool":
                    print(f"Result: {message.content}")

            print("\nDataPilot AI:")
            print(response["messages"][-1].text)

        except Exception as error:
            print(f"Error: {error}")


if __name__ == "__main__":
    main()
