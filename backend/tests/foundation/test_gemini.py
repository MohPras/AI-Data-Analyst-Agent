
from app.core.llm import get_llm


def main():
    print("Menghubungkan DataPilot AI dengan Gemini...")

    model = get_llm()

    response = model.invoke(
        "Perkenalkan dirimu sebagai DataPilot AI, "
        "sebuah AI Data Analyst Assistant, "
        "dalam bahasa Indonesia."
    )

    print("\nRespons Gemini:")
    print(response.text)


if __name__ == "__main__":
    main()
