"""The ringer -- an isolated, swappable side effect.

Making a portable *sound* with zero dependencies is genuinely awkward, so this
is a deliberate pragmatic choice rather than a "best" one:
  1. Try a native player if one is obviously available (afplay / winsound / paplay).
  2. Otherwise fall back to the terminal bell (\\a), which works everywhere.
A production build would depend on a real audio library and ship a sound asset;
that dependency isn't worth it for this exercise. Ring is a single function so
it can be swapped for a no-op in tests.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import time
from pathlib import Path


def _native_command() -> list[str] | None:
    if sys.platform == "darwin":
        snd = "/System/Library/Sounds/Ping.aiff"
        if shutil.which("afplay") and Path(snd).exists():
            return ["afplay", snd]
    elif sys.platform.startswith("linux"):
        for player in ("paplay", "aplay"):
            if shutil.which(player):
                for snd in (
                    "/usr/share/sounds/freedesktop/stereo/alarm-clock-elapsed.oga",
                    "/usr/share/sounds/alsa/Front_Center.wav",
                ):
                    if Path(snd).exists():
                        return [player, snd]
    return None


def ring(duration_s: float = 1.5) -> None:
    """Ring for roughly `duration_s` seconds using the best available method."""
    if sys.platform == "win32":
        try:
            import winsound
            winsound.Beep(880, int(duration_s * 1000))
            return
        except Exception:
            pass
    cmd = _native_command()
    if cmd:
        try:
            subprocess.run(cmd, timeout=duration_s + 2,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return
        except Exception:
            pass  # fall through to the bell
    end = time.monotonic() + duration_s
    while time.monotonic() < end:
        sys.stdout.write("\a")
        sys.stdout.flush()
        time.sleep(0.25)
