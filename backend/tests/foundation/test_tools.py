
from app.tools.statistics import STATISTICAL_TOOLS


def main():
    numbers = [10, 20, 30, 40, 50]

    print("Dataset:", numbers)
    print("\nHasil Statistical Tools:")

    for tool in STATISTICAL_TOOLS:
        result = tool.invoke({"numbers": numbers})
        print(f"{tool.name}: {result}")


if __name__ == "__main__":
    main()
