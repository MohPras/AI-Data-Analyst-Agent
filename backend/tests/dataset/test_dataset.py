
from app.services.dataset_service import (
    list_datasets,
    load_dataset,
)


def main():
    print("=== Available Datasets ===")
    datasets = list_datasets()
    print(datasets)

    print("\n=== Load Dataset ===")
    df = load_dataset("sales.csv")

    print("\n=== Dataset Preview ===")
    print(df.head())

    print("\n=== Dataset Shape ===")
    print(f"Rows: {df.shape[0]}")
    print(f"Columns: {df.shape[1]}")

    print("\n=== Column Names ===")
    print(df.columns.tolist())

    print("\n=== Data Types ===")
    print(df.dtypes)

    print("\n=== Dataset Validation ===")
    assert df.shape == (10, 7)
    assert "sales.csv" in datasets

    print("Dataset loaded successfully!")


if __name__ == "__main__":
    main()
