"""Runtime path configuration for local and Google Colab environments."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ProjectPaths:
    """Resolved paths for code, data, SQL, and outputs."""

    repo_root: Path
    drive_root: Path | None = None

    @property
    def data_root(self) -> Path:
        """Return Google Drive datasets directory if mounted, else local data directory."""
        if self.drive_root is not None and (self.drive_root / "datasets").exists():
            return self.drive_root / "datasets"
        return self.repo_root / "data"

    @property
    def raw_data(self) -> Path:
        return self.data_root / "raw"

    @property
    def processed_data(self) -> Path:
        return self.data_root / "processed"

    @property
    def metadata(self) -> Path:
        return self.data_root / "metadata"

    @property
    def sql_dir(self) -> Path:
        return self.repo_root / "sql"

    @property
    def outputs_dir(self) -> Path:
        if self.drive_root is not None and (self.drive_root / "outputs").exists():
            return self.drive_root / "outputs"
        return self.repo_root / "outputs"


def get_paths(
    repo_root: Path | str | None = None,
    drive_root: Path | str = "/content/drive/MyDrive/NeuroLens",
) -> ProjectPaths:
    """Resolve repository and optional Google Drive paths."""
    resolved_repo = Path(repo_root) if repo_root else Path(__file__).resolve().parent.parent
    drive_path = Path(drive_root)
    return ProjectPaths(
        repo_root=resolved_repo,
        drive_root=drive_path if drive_path.exists() else None,
    )
