"""Per-process CPU, memory and disk I/O. Collects names and counters only:
no command lines, file paths or contents.  python monitor.py [--interval 2] [--csv out.csv]"""
import argparse, csv, time, psutil

def counters():
    out = {}
    for p in psutil.process_iter():
        try:
            with p.oneshot():
                t = p.cpu_times()
                try:
                    io = p.io_counters(); r, w = io.read_bytes, io.write_bytes
                except (psutil.AccessDenied, AttributeError):
                    r = w = None
                out[(p.pid, p.create_time())] = (p.name(), t.user + t.system, p.memory_info().rss, r, w)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    return out

def rates(old, new, dt):
    rows = []
    for k, (name, cpu, rss, r, w) in new.items():
        if k not in old: continue
        _, cpu0, _, r0, w0 = old[k]
        rows.append({"pid": k[0], "name": name, "cpu_pct": round(100 * (cpu - cpu0) / dt, 1),
            "mem_mb": round(rss / 1e6, 1),
            "read_kbs": None if r is None or r0 is None else round((r - r0) / dt / 1024, 1),
            "write_kbs": None if w is None or w0 is None else round((w - w0) / dt / 1024, 1)})
    return sorted(rows, key=lambda x: (-x["cpu_pct"], -x["mem_mb"]))

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--interval", type=float, default=2); ap.add_argument("--csv")
    ap.add_argument("--count", type=int, default=0, help="0 = run until Ctrl+C")
    a = ap.parse_args()
    old, t0, n = counters(), time.monotonic(), 0
    try:
        while not a.count or n < a.count:
            time.sleep(a.interval)
            new, t1 = counters(), time.monotonic()
            rows = rates(old, new, t1 - t0)[:10]
            print(f"\n{'PID':>7} {'NAME':<20}{'CPU%':>7}{'MEM MB':>9}{'R KB/s':>9}{'W KB/s':>9}")
            for x in rows:
                print(f"{x['pid']:>7} {x['name'][:19]:<20}{x['cpu_pct']:>7}{x['mem_mb']:>9}{str(x['read_kbs']):>9}{str(x['write_kbs']):>9}")
            if a.csv and rows:
                with open(a.csv, "a", newline="") as f:
                    wr = csv.DictWriter(f, ["time", *rows[0]])
                    if f.tell() == 0: wr.writeheader()
                    wr.writerows({"time": int(time.time()), **x} for x in rows)
            old, t0, n = new, t1, n + 1
    except KeyboardInterrupt:
        pass
