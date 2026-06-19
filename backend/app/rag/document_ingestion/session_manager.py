import uuid
from datetime import datetime
from pathlib import Path


def generate_session_id() -> str:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    unique_id = uuid.uuid4().hex[:8]
    return f"session_{timestamp}_{unique_id}"


class SessionPathManager:
    def __init__(
        self,
        temp_base: str = "data",
        faiss_base: str = "faiss_index",
        use_session_dirs: bool = True,
        session_id: str | None = None,
    ):
        self.use_session_dirs = use_session_dirs
        self.session_id = session_id or generate_session_id()

        self.temp_base = Path(temp_base)
        self.faiss_base = Path(faiss_base)

        self.temp_base.mkdir(parents=True, exist_ok=True)
        self.faiss_base.mkdir(parents=True, exist_ok=True)

        self.temp_dir = self._resolve_dir(self.temp_base)
        self.faiss_dir = self._resolve_dir(self.faiss_base)

    def _resolve_dir(self, base: Path) -> Path:
        if self.use_session_dirs:
            directory = base / self.session_id
            directory.mkdir(parents=True, exist_ok=True)
            return directory
        return base
