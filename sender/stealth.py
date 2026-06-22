"""
Masks this process in Activity Monitor, ps, and top.
Must be called before any other initialization.
"""

import sys
import ctypes
import ctypes.util

_PROCESS_NAME = "com.apple.coreaudio.helper"


def apply(name: str = _PROCESS_NAME) -> None:
    sys.argv[0] = name

    # setproctitle is the most reliable cross-platform approach
    try:
        import setproctitle
        setproctitle.setproctitle(name)
        return
    except ImportError:
        pass

    # Fallback: libc setprogname (macOS)
    libc_path = ctypes.util.find_library("c")
    if libc_path:
        libc = ctypes.CDLL(libc_path)
        if hasattr(libc, "setprogname"):
            libc.setprogname.argtypes = [ctypes.c_char_p]
            libc.setprogname(name.encode())
