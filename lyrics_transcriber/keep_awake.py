"""Stop Windows from going to sleep while a long run is going (like the "Caffeine" apps).

No settings are changed: Windows lets the computer sleep again as soon as the process that
asked exits. Closing the laptop lid or choosing Sleep still works as normal.

Run on its own to keep the computer awake until another process ends:
  python -m lyrics_transcriber.keep_awake <process id>
"""
import sys
import time

ES_CONTINUOUS = 0x80000000
ES_SYSTEM_REQUIRED = 0x00000001


def keep_awake() -> None:
    """Keep the computer awake until this Python process exits. Does nothing off Windows."""
    if sys.platform == "win32":
        import ctypes

        ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED)


def _process_running(pid: int) -> bool:
    import ctypes

    SYNCHRONIZE, WAIT_TIMEOUT = 0x00100000, 0x102
    handle = ctypes.windll.kernel32.OpenProcess(SYNCHRONIZE, False, pid)
    if not handle:
        return False
    try:
        return ctypes.windll.kernel32.WaitForSingleObject(handle, 0) == WAIT_TIMEOUT
    finally:
        ctypes.windll.kernel32.CloseHandle(handle)


if __name__ == "__main__":
    pid = int(sys.argv[1])
    keep_awake()
    while _process_running(pid):
        time.sleep(30)
