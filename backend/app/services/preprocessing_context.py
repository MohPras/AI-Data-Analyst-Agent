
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
        self._analysis_results: dict[str, object] = {}
        self._chart_artifacts: dict[str, dict] = {}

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

    def save_analysis_result(self, name: str, result: object) -> None:
        """Menyimpan hasil analisis bernama tanpa mengganti working DataFrame."""
        if not name or not name.strip():
            raise ValueError("Nama hasil analisis tidak boleh kosong.")
        self._analysis_results[name] = result

    def get_analysis_result(self, name: str) -> object:
        """Mengambil hasil analisis bernama."""
        if name not in self._analysis_results:
            raise KeyError(f"Hasil analisis '{name}' tidak ditemukan.")
        return self._analysis_results[name]

    def get_analysis_results(self) -> dict[str, object]:
        """Mengambil salinan registry hasil analisis."""
        from copy import deepcopy
        return deepcopy(self._analysis_results)

    def save_chart_artifact(self, artifact: dict) -> None:
        """Menyimpan chart artifact pada context workflow ini."""
        chart_id = artifact.get("chart_id")
        if not chart_id or chart_id in self._chart_artifacts:
            raise ValueError("Chart ID tidak valid atau sudah tersedia.")
        from copy import deepcopy
        self._chart_artifacts[chart_id] = deepcopy(artifact)

    def get_chart_artifact(self, chart_id: str) -> dict:
        """Mengambil chart artifact dari context workflow ini."""
        from copy import deepcopy
        if chart_id not in self._chart_artifacts:
            raise KeyError(f"Chart '{chart_id}' tidak ditemukan.")
        return deepcopy(self._chart_artifacts[chart_id])

    def update_chart_artifact(self, chart_id: str, artifact: dict) -> None:
        """Memperbarui chart artifact yang sudah terdaftar."""
        if chart_id not in self._chart_artifacts:
            raise KeyError(f"Chart '{chart_id}' tidak ditemukan.")
        from copy import deepcopy
        self._chart_artifacts[chart_id] = deepcopy(artifact)

    def get_chart_artifacts(self) -> dict[str, dict]:
        """Mengambil seluruh chart artifacts secara terisolasi."""
        from copy import deepcopy
        return deepcopy(self._chart_artifacts)
