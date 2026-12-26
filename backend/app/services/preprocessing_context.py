
import pandas as pd

from app.services.preprocessing_service import (
    create_working_copy,
    get_data_summary,
)


class PreprocessingContext:
    """Mengelola dataset sementara selama preprocessing."""

    def __init__(self, filename: str):

        self.filename = filename

        self._original_df = create_working_copy(
            filename
        )

        self._working_df = (
            self._original_df.copy(deep=True)
        )

        self._history: list[dict] = []

    def get_dataframe(self) -> pd.DataFrame:
        """Mengambil salinan working DataFrame."""

        return self._working_df.copy(deep=True)

    def update_dataframe(
        self,
        df: pd.DataFrame,
        operation: str
    ) -> None:
        """Memperbarui working DataFrame."""

        before = get_data_summary(
            self._working_df
        )

        after = get_data_summary(df)

        self._working_df = df.copy(deep=True)

        self._history.append({
            "operation": operation,
            "before": before,
            "after": after
        })

    def record_operation(
        self,
        operation: str,
        before: dict,
        after: dict | None = None,
        metadata: dict | None = None
    ) -> None:
        """Mencatat operasi yang tidak mengubah working DataFrame."""
        entry = {
            "operation": operation,
            "before": before,
            "after": after if after is not None else before,
        }

        if metadata is not None:
            entry["metadata"] = metadata

        self._history.append(entry)

    def get_summary(self) -> dict:
        """Mengambil ringkasan working dataset."""

        return get_data_summary(
            self._working_df
        )

    def get_history(self) -> list[dict]:
        """Mengambil riwayat operasi preprocessing."""

        from copy import deepcopy

        return deepcopy(self._history)

    def reset(self) -> None:
        """Mengembalikan dataset ke kondisi awal."""

        self._working_df = (
            self._original_df.copy(deep=True)
        )

        self._history.clear()
