// Crema Lab Link: Crema's logs, live, on the computer that runs the Crema Network server
// (server/cremanet/lablink.py, TCP 8381): the boot trace, Cemu's log.txt lines, crash reports and
// screenshots, so every run can be read there as it happens and none is lost when the next run
// overwrites the console's log files. Started by gui/ps4/CremaLink.cpp (Settings > Diagnostics >
// Lab Link; on by default in Crema Lab only).
//
// Records wait in a fixed ring (no malloc, no lock that allocates: the heap logs while it is being
// set up, and the crash handler sends from a signal handler) and a thread sends them. On the wire:
// one JSON hello line, then "<kind>\t<seconds>\t<text>\n" records (text escaped: \\ \n \t \r), and
// "jpg\t<seconds>\t<name>\t<bytes>\n" followed by the picture's bytes.

#include <arpa/inet.h>
#include <errno.h>
#include <fcntl.h>
#include <netinet/in.h>
#include <poll.h>
#include <pthread.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/time.h>
#include <time.h>
#include <unistd.h>

#include <atomic>
#include <mutex>
#include <string>
#include <vector>

namespace {

constexpr size_t kRingSize = 4 << 20;   // a power of two
constexpr size_t kMaxText = 16 << 10;   // longer records are cut
constexpr size_t kChunk = 64 << 10;     // one send
enum State { kBuffering, kOn, kOff };

char g_ring[kRingSize];
std::atomic<uint64_t> g_head{0};        // bytes queued (whole records only)
std::atomic<uint64_t> g_tail{0};        // bytes sent
std::atomic_flag g_writing = ATOMIC_FLAG_INIT;
std::atomic<int> g_state{kBuffering};
std::atomic<uint32_t> g_dropped{0};

sockaddr_in g_address;
char g_hello[1024];
char g_crashHello[1040];

// the newest picture (taken by the game's main thread; never touched by the crash handler)
std::mutex g_pictureMutex;
std::vector<char> g_picture;
std::string g_pictureName;
std::atomic<bool> g_pictureReady{false};

double seconds() {
    static std::atomic<int64_t> s_start{0};
    timespec now;
    clock_gettime(CLOCK_MONOTONIC, &now);
    const int64_t ns = static_cast<int64_t>(now.tv_sec) * 1000000000 + now.tv_nsec;
    int64_t start = 0;
    if (!s_start.compare_exchange_strong(start, ns))
        return static_cast<double>(ns - start) / 1e9;
    return 0.0;
}

bool escaped(char c) { return c == '\\' || c == '\n' || c == '\t' || c == '\r'; }

void sleepMs(int ms) {
    timespec wait{ms / 1000, (ms % 1000) * 1000000L};
    nanosleep(&wait, nullptr);
}

// (no MSG_NOSIGNAL: the OpenOrbis headers carry Linux's value, 0x4000, which is MSG_NBIO to the
// PS4's FreeBSD kernel; SIGPIPE is ignored instead, ps4_link_start)
bool sendAll(int fd, const char* data, size_t length) {
    while (length > 0) {
        const ssize_t sent = send(fd, data, length, 0);
        if (sent <= 0) {
            if (sent < 0 && errno == EINTR)
                continue;
            return false;
        }
        data += sent;
        length -= static_cast<size_t>(sent);
    }
    return true;
}

// A connection to the server, -1 when it doesn't answer within timeoutMs.
int connectTo(int timeoutMs) {
    const int fd = socket(AF_INET, SOCK_STREAM, 0);
    if (fd < 0)
        return -1;
    const int flags = fcntl(fd, F_GETFL, 0);
    fcntl(fd, F_SETFL, flags | O_NONBLOCK);
    int result = connect(fd, reinterpret_cast<const sockaddr*>(&g_address), sizeof(g_address));
    if (result < 0 && errno == EINPROGRESS) {
        pollfd wait{fd, POLLOUT, 0};
        int error = 0;
        socklen_t size = sizeof(error);
        result = poll(&wait, 1, timeoutMs) == 1 && getsockopt(fd, SOL_SOCKET, SO_ERROR, &error, &size) == 0 && error == 0
                     ? 0
                     : -1;
    }
    if (result < 0) {
        close(fd);
        return -1;
    }
    fcntl(fd, F_SETFL, flags);
    timeval timeout{5, 0};  // a server that stops reading doesn't hold the sender (or the crash report)
    setsockopt(fd, SOL_SOCKET, SO_SNDTIMEO, &timeout, sizeof(timeout));
    return fd;
}

// false when it didn't fit (counted in g_dropped unless it's the link's own note)
bool queueRecord(const char* kind, const char* text, size_t length, bool countDrop = true) {
    if (g_state.load(std::memory_order_relaxed) == kOff)
        return false;
    while (length > 0 && (text[length - 1] == '\n' || text[length - 1] == '\r'))
        length--;
    if (length > kMaxText)
        length = kMaxText;
    char prefix[64];
    const int prefixLength = snprintf(prefix, sizeof(prefix), "%s\t%.3f\t", kind, seconds());
    if (prefixLength <= 0 || prefixLength >= static_cast<int>(sizeof(prefix)))
        return false;
    size_t total = static_cast<size_t>(prefixLength) + length + 1;
    for (size_t i = 0; i < length; i++)
        total += escaped(text[i]);
    while (g_writing.test_and_set(std::memory_order_acquire)) {
    }
    const uint64_t head = g_head.load(std::memory_order_relaxed);
    if (head + total - g_tail.load(std::memory_order_acquire) > kRingSize) {
        g_writing.clear(std::memory_order_release);
        if (countDrop)
            g_dropped.fetch_add(1, std::memory_order_relaxed);
        return false;
    }
    uint64_t at = head;
    auto put = [&at](char c) { g_ring[at++ & (kRingSize - 1)] = c; };
    for (int i = 0; i < prefixLength; i++)
        put(prefix[i]);
    for (size_t i = 0; i < length; i++) {
        const char c = text[i];
        if (!escaped(c)) {
            put(c);
            continue;
        }
        put('\\');
        put(c == '\n' ? 'n' : c == '\t' ? 't' : c == '\r' ? 'r' : '\\');
    }
    put('\n');
    g_head.store(at, std::memory_order_release);
    g_writing.clear(std::memory_order_release);
    return true;
}

// The queued records up to the last whole one (at most kChunk bytes): false when the connection
// failed (the records stay queued and go again on the next connection).
bool sendQueued(int fd, bool* sentAny) {
    const uint64_t tail = g_tail.load(std::memory_order_relaxed);
    const uint64_t head = g_head.load(std::memory_order_acquire);
    *sentAny = false;
    if (head == tail)
        return true;
    uint64_t end = head - tail > kChunk ? tail + kChunk : head;
    while (end > tail && g_ring[(end - 1) & (kRingSize - 1)] != '\n')
        end--;
    if (end == tail)
        return true;
    const size_t from = tail & (kRingSize - 1);
    const size_t length = static_cast<size_t>(end - tail);
    const size_t first = length < kRingSize - from ? length : kRingSize - from;
    if (!sendAll(fd, g_ring + from, first) || (first < length && !sendAll(fd, g_ring, length - first)))
        return false;
    g_tail.store(end, std::memory_order_release);
    *sentAny = true;
    return true;
}

bool sendPicture(int fd) {
    std::vector<char> picture;
    std::string name;
    {
        std::lock_guard lock(g_pictureMutex);
        picture.swap(g_picture);
        name.swap(g_pictureName);
        g_pictureReady.store(false, std::memory_order_relaxed);
    }
    if (picture.empty())
        return true;
    char header[160];
    const int length = snprintf(header, sizeof(header), "jpg\t%.3f\t%s\t%zu\n", seconds(), name.c_str(), picture.size());
    return length > 0 && sendAll(fd, header, static_cast<size_t>(length)) && sendAll(fd, picture.data(), picture.size());
}

void* sender(void*) {
    int fd = -1;
    uint32_t reportedDrops = 0;
    while (g_state.load(std::memory_order_relaxed) == kOn) {
        if (fd < 0) {
            fd = connectTo(3000);
            if (fd >= 0 && !sendAll(fd, g_hello, strlen(g_hello))) {
                close(fd);
                fd = -1;
            }
            if (fd < 0) {
                sleepMs(5000);  // the server isn't running (yet): the records wait in the ring
                continue;
            }
        }
        bool sentAny = false;
        bool ok = sendQueued(fd, &sentAny);
        // (the note waits until it fits)
        const uint32_t drops = g_dropped.load(std::memory_order_relaxed);
        if (ok && drops != reportedDrops) {
            char note[96];
            const int n = snprintf(note, sizeof(note), "%u records dropped (the queue was full)", drops - reportedDrops);
            if (queueRecord("link", note, n > 0 ? static_cast<size_t>(n) : 0, false))
                reportedDrops = drops;
        }
        if (ok && g_pictureReady.load(std::memory_order_relaxed)) {
            ok = sendPicture(fd);
            sentAny = true;
        }
        if (!ok) {
            close(fd);
            fd = -1;
            sleepMs(1000);
            continue;
        }
        if (!sentAny)
            sleepMs(50);
    }
    if (fd >= 0)
        close(fd);
    return nullptr;
}

}  // namespace

// One record (any thread, any time: also before the heap exists and before the link starts - it
// waits in the ring until then). kind: "trace", "log", "info", ...
extern "C" void ps4_link_record(const char* kind, const char* text, size_t length) {
    queueRecord(kind, text, length);
}

// Sends to host:port (an IPv4 address), the hello line (a JSON object) first, then the records
// queued since the app started and every later one.
extern "C" void ps4_link_start(const char* host, int port, const char* hello) {
    int expected = kBuffering;
    if (!g_state.compare_exchange_strong(expected, kOn))
        return;
    memset(&g_address, 0, sizeof(g_address));
    g_address.sin_family = AF_INET;
    g_address.sin_port = htons(static_cast<uint16_t>(port));
    if (inet_pton(AF_INET, host, &g_address.sin_addr) != 1) {
        g_state.store(kOff);
        return;
    }
    snprintf(g_hello, sizeof(g_hello), "%s\n", hello);
    // the crash report's connection: the same session, marked as the crash part
    snprintf(g_crashHello, sizeof(g_crashHello), "{\"part\": \"crash\", %s\n", hello[0] == '{' ? hello + 1 : "}");
    signal(SIGPIPE, SIG_IGN);  // a server that goes away mid-send would end the app
    pthread_t thread;
    if (pthread_create(&thread, nullptr, sender, nullptr) == 0) {
        pthread_setname_np(thread, "CremaLink");
        pthread_detach(thread);
    } else {
        g_state.store(kOff);
    }
}

// Off: the queued records are dropped and no more are kept.
extern "C" void ps4_link_off(void) {
    g_state.store(kOff);
    while (g_writing.test_and_set(std::memory_order_acquire)) {
    }
    g_tail.store(g_head.load(std::memory_order_relaxed), std::memory_order_release);
    g_writing.clear(std::memory_order_release);
}

extern "C" int ps4_link_on(void) { return g_state.load(std::memory_order_relaxed) == kOn; }

// Bytes queued and not sent yet.
extern "C" size_t ps4_link_pending(void) {
    return static_cast<size_t>(g_head.load(std::memory_order_acquire) - g_tail.load(std::memory_order_acquire));
}

// A JPEG for the PC; only the newest waits (sent between the records).
extern "C" void ps4_link_picture(const char* name, const void* data, size_t size) {
    if (g_state.load(std::memory_order_relaxed) != kOn || size == 0)
        return;
    std::lock_guard lock(g_pictureMutex);
    g_picture.assign(static_cast<const char*>(data), static_cast<const char*>(data) + size);
    g_pictureName = name;
    g_pictureReady.store(true, std::memory_order_relaxed);
}

// The crash handler, after it wrote crash.log (and Cemu wrote the guest state into log.txt): the
// queued records go first (the sender thread runs on meanwhile; at most 2 s), then crash.log from
// `from` to its end on a connection of its own. No malloc, no locks.
extern "C" void ps4_link_crash(const char* path, long from) {
    if (g_state.load(std::memory_order_relaxed) != kOn)
        return;
    for (int i = 0; i < 40 && g_tail.load(std::memory_order_acquire) != g_head.load(std::memory_order_acquire); i++)
        sleepMs(50);
    const int fd = connectTo(2000);
    if (fd < 0)
        return;
    const int in = sendAll(fd, g_crashHello, strlen(g_crashHello)) ? open(path, O_RDONLY) : -1;
    if (in >= 0 && lseek(in, from, SEEK_SET) == from) {
        static char raw[8192];
        static char record[sizeof(raw) * 2 + 64];
        ssize_t n;
        while ((n = read(in, raw, sizeof(raw))) > 0) {
            int length = snprintf(record, 64, "crash\t%.3f\t", seconds());
            for (ssize_t i = 0; i < n; i++) {
                const char c = raw[i];
                if (escaped(c)) {
                    record[length++] = '\\';
                    record[length++] = c == '\n' ? 'n' : c == '\t' ? 't' : c == '\r' ? 'r' : '\\';
                } else {
                    record[length++] = c;
                }
            }
            record[length++] = '\n';
            if (!sendAll(fd, record, static_cast<size_t>(length)))
                break;
        }
    }
    if (in >= 0)
        close(in);
    close(fd);
}
