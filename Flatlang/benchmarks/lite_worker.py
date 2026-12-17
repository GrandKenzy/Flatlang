"""One fresh FlatlangLite compilation; no tracemalloc or sampling thread."""

import ctypes
from pathlib import Path
import json
import sys
from time import perf_counter, process_time


sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "FlatlangLite"))
from main import link_project


if sys.platform == "win32":
    from ctypes import wintypes

    class ProcessMemoryCounters(ctypes.Structure):
        _fields_ = [
            ("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
            ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
            ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
            ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t),
        ]

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    psapi = ctypes.WinDLL("psapi", use_last_error=True)
    kernel.GetCurrentProcess.argtypes = []
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    psapi.GetProcessMemoryInfo.argtypes = [
        wintypes.HANDLE, ctypes.POINTER(ProcessMemoryCounters), wintypes.DWORD,
    ]
    psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
    handle = kernel.GetCurrentProcess()

    def peak_rss():
        counters = ProcessMemoryCounters()
        counters.cb = ctypes.sizeof(counters)
        if not psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb):
            raise ctypes.WinError(ctypes.get_last_error())
        return counters.PeakWorkingSetSize
else:
    import resource

    def peak_rss():
        value = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return value if sys.platform == "darwin" else value * 1024


def main():
    if len(sys.argv) != 3:
        raise SystemExit("Usage: lite_worker.py linker output.bin")
    linker = Path(sys.argv[1])
    baseline = peak_rss()
    cpu_start = process_time()
    start = perf_counter()
    compilation, _ = link_project(linker)
    # The C API already assembles the complete binary before returning.
    binary = compilation.binary()
    elapsed = perf_counter() - start
    cpu = process_time() - cpu_start
    peak = peak_rss()
    Path(sys.argv[2]).write_bytes(binary.data)
    print(json.dumps({
        "compile_seconds": elapsed, "cpu_seconds": cpu,
        "baseline_peak_rss_bytes": baseline, "peak_rss_bytes": peak,
        "bit_count": binary.bit_length, "byte_count": len(binary.data),
    }))


if __name__ == "__main__":
    main()
