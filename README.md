# Ghostwire
## ghostwire
    cd ghostwire && pip install -r requirements.txt
    python monitor.py               # user-space polling
    sudo bpftrace io_events.bt      # Linux only, kernel events
The kernel script counts bytes moved by read/write calls (files, pipes, sockets),
not just disk, and does not feed into monitor.py yet.
