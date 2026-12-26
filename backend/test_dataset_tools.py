
from pprint import pprint

from app.tools.dataset import (
    list_datasets,
    get_dataset_info,
    preview_dataset,
    get_dataset_columns,
    get_dataset_quality,
)


def main():
    filename = "sales.csv"

    print("\n=== List Datasets ===")
    pprint(list_datasets.invoke({}))

    print("\n=== Dataset Information ===")
    pprint(get_dataset_info.invoke({
        "filename": filename
    }))

    print("\n=== Dataset Preview ===")
    pprint(preview_dataset.invoke({
        "filename": filename,
        "rows": 3
    }))

    print("\n=== Dataset Columns ===")
    pprint(get_dataset_columns.invoke({
        "filename": filename
    }))

    print("\n=== Dataset Quality ===")
    pprint(get_dataset_quality.invoke({
        "filename": filename
    }))

    print("\nAll dataset tools executed successfully!")


if __name__ == "__main__":
    main()
