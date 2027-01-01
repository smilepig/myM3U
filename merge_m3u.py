#!/usr/bin/env python3
"""Merge Beijing Unicom IPTV playlist A (channel order) with playlist B (EPG metadata & logos).

Outputs a new M3U using `rtp://` URLs suitable for rtp2httpd.
Zero external dependencies (Python standard library only).
"""

import os
import re
import sys
import urllib.request

URL_A = os.environ.get(
    "PLAYLIST_A_URL",
    "https://raw.githubusercontent.com/qwerttvv/Beijing-IPTV/master/IPTV-Unicom.m3u",
)
URL_B = os.environ.get(
    "PLAYLIST_B_URL",
    "https://raw.githubusercontent.com/zzzz0317/beijing-unicom-iptv-playlist/refs/heads/main/iptv-multicast.m3u",
)
EPG_URL = os.environ.get(
    "EPG_URL",
    "https://raw.githubusercontent.com/zzzz0317/beijing-unicom-iptv-playlist/refs/heads/main/epg.xml.gz",
)
OUTPUT_PATH = os.environ.get("OUTPUT_PATH", "playlist.m3u")

MULTICAST_RE = re.compile(r"(?:(?:rtp|udp)://|/(?:rtp|udp)/)(\d{1,3}(?:\.\d{1,3}){3}:\d+)")
IP_PORT_RE = re.compile(r"(\d{1,3}(?:\.\d{1,3}){3}:\d+)")
CHANNEL_NUM_RE = re.compile(r'channel-number="[^"]*"')


def fetch_text(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "myM3U-merger/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8", errors="replace")


def parse_m3u(text: str):
    """Return (header_line, list_of_entries).

    Each entry is a dict: {"extinf": str, "url": str, "addr": str | None}.
    Commented-out entries (lines starting with '# ' or '#\t') are skipped.
    """
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    header = None
    entries = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("#EXTM3U"):
            header = line
            i += 1
        elif line.startswith("#EXTINF"):
            extinf = line
            url = ""
            if i + 1 < len(lines) and not lines[i + 1].startswith("#"):
                url = lines[i + 1]
                i += 2
            else:
                i += 1
            if not url:
                continue
            m = MULTICAST_RE.search(url)
            if m:
                addr = m.group(1)
            else:
                matches = IP_PORT_RE.findall(url)
                addr = matches[-1] if matches else None
            entries.append({"extinf": extinf, "url": url, "addr": addr})
        else:
            i += 1
    return header, entries


def set_channel_number(extinf: str, num: int) -> str:
    if CHANNEL_NUM_RE.search(extinf):
        return CHANNEL_NUM_RE.sub(f'channel-number="{num}"', extinf, count=1)
    return extinf.replace("#EXTINF:-1", f'#EXTINF:-1 channel-number="{num}"', 1)


def main() -> int:
    print(f"Fetching A: {URL_A}")
    text_a = fetch_text(URL_A)
    print(f"Fetching B: {URL_B}")
    text_b = fetch_text(URL_B)

    _, entries_a = parse_m3u(text_a)
    header_b, entries_b = parse_m3u(text_b)

    # Index playlist B by multicast IP:port
    b_by_addr = {}
    for entry in entries_b:
        if entry["addr"] and entry["addr"] not in b_by_addr:
            b_by_addr[entry["addr"]] = entry

    header = header_b or f'#EXTM3U name="bj-unicom-iptv" x-tvg-url="{EPG_URL}"'
    if "x-tvg-url=" not in header:
        header = f'{header} x-tvg-url="{EPG_URL}"'

    out_lines = [header]
    matched = 0
    unmatched = []
    seen_addrs = set()
    channel_num = 1

    for entry_a in entries_a:
        addr = entry_a["addr"]
        if addr and addr in seen_addrs:
            continue
        if addr:
            seen_addrs.add(addr)

        if addr and addr in b_by_addr:
            entry_b = b_by_addr[addr]
            extinf = set_channel_number(entry_b["extinf"], channel_num)
            out_lines.append(extinf)
            out_lines.append(entry_b["url"])
            matched += 1
        else:
            extinf = set_channel_number(entry_a["extinf"], channel_num)
            url = f"rtp://{addr}" if addr else entry_a["url"]
            out_lines.append(extinf)
            out_lines.append(url)
            name = entry_a["extinf"].split(",")[-1]
            unmatched.append(f"{name} ({addr or entry_a['url']})")
        channel_num += 1

    with open(OUTPUT_PATH, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out_lines) + "\n")

    total = channel_num - 1
    print(f"Wrote {OUTPUT_PATH}: {total} channels ({matched} matched with B, {len(unmatched)} kept from A)")
    if unmatched:
        print("Unmatched channels (kept with A metadata):")
        for item in unmatched:
            print(f"  - {item}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
