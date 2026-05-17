from abc import ABC, abstractmethod

from app.schemas import JobCreate


class BaseScraper(ABC):
    source_name: str

    @abstractmethod
    def scrape(self) -> list[JobCreate]:
        """Fetch raw data and return normalized JobCreate objects."""
        ...

    def run(self) -> list[JobCreate]:
        try:
            return self.scrape()
        except Exception as exc:
            raise RuntimeError(f"[{self.source_name}] scrape failed: {exc}") from exc
