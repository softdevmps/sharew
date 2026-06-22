from abc import ABC, abstractmethod


class CaptureMethod(ABC):
    layer: str
    name: str

    @abstractmethod
    def grab(self, monitor: int, quality: int) -> bytes:
        ...

    def test(self) -> bool:
        try:
            self.grab(0, 20)
            return True
        except Exception:
            return False
