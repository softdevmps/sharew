import os
import sys


class Config:
    def __init__(
        self,
        server_url: str = "",
        token: str = "",
        fps: int = 15,
        quality: int = 70,
        monitor: int = 0,
    ):
        self.server_url = server_url.rstrip("/")
        self.token = token
        self.fps = fps
        self.quality = quality
        self.monitor = monitor

    @classmethod
    def from_args(cls, args) -> "Config":
        return cls(
            server_url=args.server or os.environ.get("SHAREW_SERVER", ""),
            token=args.token or os.environ.get("SHAREW_TOKEN", ""),
            fps=args.fps or int(os.environ.get("SHAREW_FPS", "15")),
            quality=args.quality or int(os.environ.get("SHAREW_QUALITY", "70")),
            monitor=args.monitor if args.monitor is not None else int(os.environ.get("SHAREW_MONITOR", "0")),
        )

    def validate(self) -> None:
        errors = []
        if not self.server_url:
            errors.append("--server or SHAREW_SERVER env var is required")
        if not self.token:
            errors.append("--token or SHAREW_TOKEN env var is required")
        if not (1 <= self.fps <= 60):
            errors.append("--fps must be between 1 and 60")
        if not (1 <= self.quality <= 95):
            errors.append("--quality must be between 1 and 95")
        if errors:
            for e in errors:
                print(f"[sharew] Error: {e}", file=sys.stderr)
            sys.exit(1)
