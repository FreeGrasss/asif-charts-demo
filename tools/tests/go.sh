(python3 -m http.server 8140 >/dev/null 2>&1 & echo $! > /tmp/srv.pid); sleep 1; python3 "$@" 2>&1 | grep -v "proxy\|^- \|^If\|^Allowed\|^Use"; kill $(cat /tmp/srv.pid)
