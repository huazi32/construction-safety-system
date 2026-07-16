import os
import tempfile
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parent.parent
ULTRALYTICS_CONFIG_DIR = Path(tempfile.gettempdir()) / "construction-safety-system" / "ultralytics"

os.environ.setdefault("YOLO_CONFIG_DIR", str(ULTRALYTICS_CONFIG_DIR))


class Settings(BaseSettings):
    app_name: str = "施工工地人员安全规范监管系统"
    app_version: str = "0.1.0"
    data_dir: Path = PROJECT_ROOT / "data"
    upload_dir: Path = PROJECT_ROOT / "data" / "uploads"
    db_path: Path = PROJECT_ROOT / "data" / "safety_system.db"
    model_path: Path = PROJECT_ROOT / "runs" / "gpu_helmet_person_fast512" / "weights" / "best.pt"
    detector_mode: str = "auto"
    max_upload_mb: int = 10
    default_site_name: str = "一号施工现场"

    model_config = SettingsConfigDict(
        env_prefix="CSS_",
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        protected_namespaces=("settings_",),
    )

    @staticmethod
    def _resolve_path(path: Path) -> Path:
        return path if path.is_absolute() else (PROJECT_ROOT / path).resolve()

    def ensure_directories(self) -> None:
        self.data_dir = self._resolve_path(self.data_dir)
        self.upload_dir = self._resolve_path(self.upload_dir)
        self.db_path = self._resolve_path(self.db_path)
        self.model_path = self._resolve_path(self.model_path)

        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        self.model_path.parent.mkdir(parents=True, exist_ok=True)
        ULTRALYTICS_CONFIG_DIR.mkdir(parents=True, exist_ok=True)


settings = Settings()
