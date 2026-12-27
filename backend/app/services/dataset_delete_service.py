from app.services.dataset_service import get_dataset_path


def delete_dataset(filename: str) -> None:
    """Menghapus satu original dataset yang sudah tervalidasi."""
    path = get_dataset_path(filename)
    path.unlink()
