#include "internal.h"

#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <psapi.h>

static double wall_seconds(void) {
    LARGE_INTEGER ticks, frequency;
    QueryPerformanceCounter(&ticks);
    QueryPerformanceFrequency(&frequency);
    return (double)ticks.QuadPart / (double)frequency.QuadPart;
}

static double cpu_seconds(void) {
    FILETIME created, exited, kernel, user;
    if (!GetProcessTimes(GetCurrentProcess(), &created, &exited, &kernel, &user))
        return -1.0;
    ULARGE_INTEGER k, u;
    k.LowPart = kernel.dwLowDateTime; k.HighPart = kernel.dwHighDateTime;
    u.LowPart = user.dwLowDateTime; u.HighPart = user.dwHighDateTime;
    return (double)(k.QuadPart + u.QuadPart) / 10000000.0;
}

static size_t peak_rss(void) {
    PROCESS_MEMORY_COUNTERS counters;
    memset(&counters, 0, sizeof(counters));
    counters.cb = sizeof(counters);
    if (!GetProcessMemoryInfo(GetCurrentProcess(), &counters, sizeof(counters)))
        return 0;
    return (size_t)counters.PeakWorkingSetSize;
}
#else
#include <sys/resource.h>
#include <time.h>

static double wall_seconds(void) {
    struct timespec now;
    if (clock_gettime(CLOCK_MONOTONIC, &now)) return -1.0;
    return (double)now.tv_sec + (double)now.tv_nsec / 1000000000.0;
}

static double cpu_seconds(void) {
    struct rusage usage;
    if (getrusage(RUSAGE_SELF, &usage)) return -1.0;
    return (double)usage.ru_utime.tv_sec + (double)usage.ru_stime.tv_sec +
        ((double)usage.ru_utime.tv_usec + (double)usage.ru_stime.tv_usec) / 1000000.0;
}

static size_t peak_rss(void) {
    struct rusage usage;
    if (getrusage(RUSAGE_SELF, &usage)) return 0;
#ifdef __APPLE__
    return (size_t)usage.ru_maxrss;
#else
    return (size_t)usage.ru_maxrss * 1024;
#endif
}
#endif

static int run(int argc, char **argv) {
    if (argc != 3) {
        fprintf(stderr, "Usage: flatlang_bench linker output.bin\n");
        return 2;
    }
    size_t baseline = peak_rss();
    double cpu_start = cpu_seconds(), start = wall_seconds();
    FlResult result = {0};
    int status = fl_compile_project(argv[1], &result);
    double elapsed = wall_seconds() - start, cpu = cpu_seconds() - cpu_start;
    size_t peak = peak_rss();
    if (!status && (!baseline || !peak || elapsed < 0 || cpu_start < 0 || cpu < 0)) {
        fprintf(stderr, "Unable to measure process resources\n");
        fl_result_free(&result);
        return 1;
    }
    /* Resource snapshots exclude output serialization and arena release. */
    if (!status) status = fl_result_write(&result, argv[2]);
    if (status) {
        fprintf(stderr, "Compilation failed: %s\n", result.error);
        fl_result_free(&result);
        return 1;
    }
    printf("{\"compile_seconds\":%.9f,\"cpu_seconds\":%.9f,"
           "\"baseline_peak_rss_bytes\":%zu,\"peak_rss_bytes\":%zu,"
           "\"bit_count\":%zu,\"byte_count\":%zu}\n",
           elapsed, cpu, baseline, peak, result.bit_count, result.byte_count);
    fl_result_free(&result);
    return 0;
}

int main(int argc, char **argv) {
    char **arguments = fl_arguments(&argc, argv);
    if (!arguments) return 1;
    int status = run(argc, arguments);
    fl_arguments_free(argc, arguments);
    return status;
}
