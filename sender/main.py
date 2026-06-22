#!/usr/bin/env python3

import asyncio
import time
import argparse
import sys
import websockets
from capture import capture_frame, list_monitors
from config import Config


async def stream(cfg: Config) -> None:
    url = f"{cfg.server_url}/ws/sender?token={cfg.token}"
    print(f"[sharew] Connecting to {cfg.server_url} ...")

    reconnect_delay = 2

    while True:
        try:
            async with websockets.connect(
                url,
                max_size=None,
                ping_interval=20,
                ping_timeout=10,
            ) as ws:
                print(f"[sharew] Connected. Streaming monitor {cfg.monitor} at {cfg.fps} fps, quality {cfg.quality}")
                reconnect_delay = 2
                frame_interval = 1.0 / cfg.fps

                while True:
                    t0 = time.monotonic()
                    try:
                        jpeg = capture_frame(cfg.monitor, cfg.quality)
                        await ws.send(jpeg)
                    except Exception as e:
                        print(f"[sharew] Frame error: {e}", file=sys.stderr)

                    elapsed = time.monotonic() - t0
                    sleep = frame_interval - elapsed
                    if sleep > 0:
                        await asyncio.sleep(sleep)

        except websockets.exceptions.InvalidStatusCode as e:
            if e.status_code == 403:
                print("[sharew] Auth failed — check your token.", file=sys.stderr)
                sys.exit(1)
            print(f"[sharew] Server rejected connection ({e.status_code}), retrying in {reconnect_delay}s ...")
        except (OSError, websockets.exceptions.ConnectionClosed) as e:
            print(f"[sharew] Connection lost ({e}), retrying in {reconnect_delay}s ...")

        await asyncio.sleep(reconnect_delay)
        reconnect_delay = min(reconnect_delay * 2, 30)


def main() -> None:
    parser = argparse.ArgumentParser(description="sharew sender — stream your screen")
    parser.add_argument("--server", help="Receiver URL (e.g. wss://myapp.onrender.com)")
    parser.add_argument("--token", help="Auth token")
    parser.add_argument("--fps", type=int, help="Frames per second")
    parser.add_argument("--quality", type=int, help="JPEG quality 1-95")
    parser.add_argument("--monitor", type=int, help="Monitor index (0=all, 1=primary)")
    parser.add_argument("--list-monitors", action="store_true", help="List available monitors and exit")
    args = parser.parse_args()

    if args.list_monitors:
        for i, m in enumerate(list_monitors()):
            label = "all screens" if i == 0 else f"display {i}"
            print(f"  [{i}] {label}: {m['width']}x{m['height']} @ ({m['left']},{m['top']})")
        return

    cfg = Config.from_args(args)
    cfg.validate()

    try:
        asyncio.run(stream(cfg))
    except KeyboardInterrupt:
        print("\n[sharew] Stopped.")


if __name__ == "__main__":
    main()
