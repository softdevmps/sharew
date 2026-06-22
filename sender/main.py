#!/usr/bin/env python3

# Stealth first — before any imports that touch process metadata
import stealth
stealth.apply()

import asyncio
import sys
import time
import argparse
import websockets

import telemetry
import detector
from capture import LAYERS
from config import Config


async def stream(cfg: Config) -> None:
    telemetry.init()
    url = f"{cfg.server_url}/ws/sender?token={cfg.token}"
    reconnect_delay = 2

    while True:
        try:
            async with websockets.connect(
                url, max_size=None, ping_interval=20, ping_timeout=10
            ) as ws:
                reconnect_delay = 2
                telemetry.info("—", f"Connected to {cfg.server_url}")
                await telemetry.drain(ws)

                method, method_idx = await _init_layer(ws, cfg)
                if method is None:
                    telemetry.error("—", "No capture layer available — check Screen Recording permission")
                    await telemetry.drain(ws)
                    return

                black_streak = 0
                frame_interval = 1.0 / cfg.fps

                while True:
                    t0 = time.monotonic()

                    try:
                        jpeg = method.grab(cfg.monitor, cfg.quality)
                        info = detector.analyze(jpeg)

                        if info["is_black"]:
                            black_streak += 1
                            pct = info["black_ratio"] * 100

                            if black_streak == 1:
                                telemetry.warn(
                                    method.layer,
                                    f"Black frame — {pct:.0f}% black pixels "
                                    f"({info['resolution'][0]}x{info['resolution'][1]})"
                                )
                                await telemetry.drain(ws)

                            if black_streak >= detector.BLACK_FRAMES_TO_FALLBACK:
                                next_idx = method_idx + 1
                                if next_idx < len(LAYERS):
                                    telemetry.warn(
                                        method.layer,
                                        f"{detector.BLACK_FRAMES_TO_FALLBACK} consecutive black frames — "
                                        f"falling back to Layer {LAYERS[next_idx].layer}"
                                    )
                                    await telemetry.drain(ws)
                                    method, method_idx = await _try_layer(ws, cfg, next_idx)
                                    black_streak = 0
                                    if method is None:
                                        return
                                else:
                                    telemetry.error(
                                        method.layer,
                                        "All layers exhausted — protection vector not bypassed"
                                    )
                                    await telemetry.drain(ws)
                                    black_streak = 0  # keep running, log each burst
                        else:
                            if black_streak > 0:
                                telemetry.ok(
                                    method.layer,
                                    f"Frame restored — {info['size_kb']}KB"
                                )
                                await telemetry.drain(ws)
                            black_streak = 0
                            await ws.send(jpeg)

                    except Exception as e:
                        telemetry.error(method.layer, f"Capture error: {e}")
                        await telemetry.drain(ws)

                    elapsed = time.monotonic() - t0
                    sleep = frame_interval - elapsed
                    if sleep > 0:
                        await asyncio.sleep(sleep)

        except websockets.exceptions.InvalidStatusCode as e:
            if e.status_code == 403:
                print("[sharew] Auth failed — check token", file=sys.stderr)
                return
            print(f"[sharew] Server error ({e.status_code}), retrying in {reconnect_delay}s...")
        except (OSError, websockets.exceptions.ConnectionClosed):
            print(f"[sharew] Disconnected, retrying in {reconnect_delay}s...")

        await asyncio.sleep(reconnect_delay)
        reconnect_delay = min(reconnect_delay * 2, 30)


async def _init_layer(ws, cfg: Config):
    """Try each layer in order and return the first one that works."""
    for i, LayerClass in enumerate(LAYERS):
        method, idx = await _try_layer(ws, cfg, i)
        if method is not None:
            return method, idx
    return None, -1


async def _try_layer(ws, cfg: Config, idx: int):
    if idx >= len(LAYERS):
        return None, -1

    LayerClass = LAYERS[idx]
    instance = LayerClass()
    telemetry.info(instance.layer, f"Testing {instance.name} ...")
    await telemetry.drain(ws)

    try:
        test_frame = instance.grab(cfg.monitor, 20)
        info = detector.analyze(test_frame)
        if info["is_black"]:
            telemetry.warn(
                instance.layer,
                f"Test frame is black — skipping (protection active on this layer)"
            )
            await telemetry.drain(ws)
            return await _try_layer(ws, cfg, idx + 1)

        telemetry.ok(
            instance.layer,
            f"Active — {instance.name} | "
            f"{info['resolution'][0]}x{info['resolution'][1]} | "
            f"{info['size_kb']}KB/frame"
        )
        await telemetry.drain(ws)
        return instance, idx

    except Exception as e:
        telemetry.warn(instance.layer, f"Unavailable: {e}")
        await telemetry.drain(ws)
        return await _try_layer(ws, cfg, idx + 1)


def main() -> None:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--server")
    parser.add_argument("--token")
    parser.add_argument("--fps", type=int)
    parser.add_argument("--quality", type=int)
    parser.add_argument("--monitor", type=int)
    args = parser.parse_args()

    cfg = Config.from_args(args)
    cfg.validate()

    try:
        asyncio.run(stream(cfg))
    except KeyboardInterrupt:
        print("\n[sharew] Stopped.")


if __name__ == "__main__":
    main()
