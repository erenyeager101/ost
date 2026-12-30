#!/usr/bin/env python3
import os, sys, json, time, socket, subprocess
from pathlib import Path

DIR = Path.home() / "Music/OST/Playlists"
DIR.mkdir(parents=True, exist_ok=True)
SOCK = f"/tmp/ost-{os.getuid()}.sock"
current = None
selected_url = None
selected_title = None
seq = 0

def ipc(command):
    global seq
    seq += 1
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
            s.settimeout(3)
            s.connect(SOCK)
            s.sendall((json.dumps({"command":command,"request_id":seq})+"\n").encode())
            f = s.makefile()
            while True:
                r = json.loads(f.readline())
                if r.get("request_id") == seq:
                    return r.get("data")
    except Exception:
        return None

def all_playlists():
    return sorted(DIR.glob("*.txt"))

def pname(p):
    return p.stem.replace("-", " ")

def create(name):
    name = name.strip().replace("/", "-").replace("\\", "-")
    if not name:
        print("Give the playlist a name.")
        return None
    p = DIR / (name.replace(" ", "-") + ".txt")
    if not p.exists():
        p.touch()
        print("Created:", pname(p))
    return p

def choose():
    items = all_playlists()
    print("\n╔══════════════════════════════════╗")
    print("║          🎧 OST LIBRARY          ║")
    print("╚══════════════════════════════════╝")
    for i,p in enumerate(items,1):
        count = len([x for x in p.read_text(errors="ignore").splitlines()
                     if x.strip() and not x.startswith("#")])
        print(f" {i}. {pname(p)} ({count} tracks)")
    print("\nType number, new <name>, or quit.")
    while True:
        v = input("🎵 library > ").strip()
        if v.lower() in ("quit","q","exit"):
            return None
        if v.lower().startswith("new "):
            return create(v[4:])
        if v.isdigit() and 1 <= int(v) <= len(items):
            return items[int(v)-1]
        print("Invalid choice.")

def start_player():
    try:
        os.unlink(SOCK)
    except FileNotFoundError:
        pass
    subprocess.Popen(
        ["mpv","--no-video","--idle=yes","--force-window=no",
         f"--input-ipc-server={SOCK}","--ytdl-format=bestaudio/best"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )
    for _ in range(50):
        if os.path.exists(SOCK):
            return True
        time.sleep(.1)
    print("MPV failed to start.")
    return False

def load_playlist(p):
    global current
    current = p
    ipc(["loadlist",str(p),"replace"])
    time.sleep(.4)
    ipc(["playlist-shuffle"])
    ipc(["set_property","pause",False])
    print("🔀 Loaded:",pname(p))

def search(query):
    global selected_url, selected_title
    if not query:
        print("Usage: search <song name>")
        return
    print(f"\n🔎 Searching YouTube: {query}")
    try:
        r = subprocess.run(
            ["yt-dlp","--flat-playlist","--no-warnings",
             "--print","%(title)s|||%(id)s",
             f"ytsearch5:{query}"],
            capture_output=True,text=True,timeout=90
        )
    except Exception as e:
        print("Search failed:",e)
        return

    results = []
    for line in r.stdout.splitlines():
        if "|||" in line:
            title, vid = line.rsplit("|||",1)
            if vid.strip():
                results.append((title.strip(),
                    "https://www.youtube.com/watch?v="+vid.strip()))

    if not results:
        print("No results. Check yt-dlp installation or internet.")
        if r.stderr:
            print(r.stderr[-500:])
        return

    print("\nChoose a result to play:")
    for i,(title,url) in enumerate(results,1):
        print(f" {i}. {title}")

    while True:
        choice = input("\n🎵 choose number (or cancel): ").strip().lower()
        if choice in ("cancel","c","q"):
            return
        if choice.isdigit() and 1 <= int(choice) <= len(results):
            selected_title, selected_url = results[int(choice)-1]
            ipc(["loadfile",selected_url,"replace"])
            ipc(["set_property","pause",False])
            print("\n▶ Now playing:",selected_title)
            print("Use 'save' to add it to a playlist.")
            return
        print("Choose a valid result number.")

def save_to(p):
    if not selected_url:
        print("Search and select a song first.")
        return
    existing = p.read_text(errors="ignore").splitlines()
    if selected_url in existing:
        print("Already saved in",pname(p))
        return
    with p.open("a") as f:
        f.write(selected_url+"\n")
    print(f"💾 Saved '{selected_title}' to {pname(p)}")

def now():
    title = ipc(["get_property","media-title"]) or "Nothing playing"
    pause = ipc(["get_property","pause"])
    print("\n♪",title)
    print("Ⅱ Paused" if pause else "▶ Playing")

def help_menu():
    print("""
╭────────────── OST 3.0 ──────────────╮
 search <name>     Search YouTube
 save              Save selected song to current playlist
 save new <name>   Create playlist and save song there
 playlists         List playlists
 select <name>     Switch playlist
 new <name>        Create playlist and switch to it
 play              Resume playback
 pause             Pause / resume
 next              Next track
 prev              Previous track
 stop              Stop playback
 now               Current track
 queue             Show queue
 shuffle           Shuffle queue
 volume <0-100>    Set volume
 help              Show commands
 quit              Exit
╰─────────────────────────────────────╯
""")

def main():
    global current
    current = choose()
    if current is None:
        return
    if not start_player():
        return
    load_playlist(current)
    print("\n✨ Welcome to OST 3.0 — Search, Play & Save!")
    help_menu()
    now()

    while True:
        try:
            parts = input("\n🎵 ost > ").strip().split(maxsplit=1)
            if not parts:
                continue
            cmd = parts[0].lower()
            arg = parts[1].strip() if len(parts)>1 else ""

            if cmd in ("quit","exit","q"):
                ipc(["quit"])
                print("🎧 OST signing off.")
                break
            elif cmd == "help":
                help_menu()
            elif cmd == "search":
                search(arg)
            elif cmd == "save":
                if arg.lower().startswith("new "):
                    p = create(arg[4:])
                    if p:
                        save_to(p)
                elif current:
                    save_to(current)
                else:
                    print("Select a playlist first.")
            elif cmd == "new":
                p = create(arg)
                if p:
                    current = p
                    print("Current playlist:",pname(current))
            elif cmd == "playlists":
                for p in all_playlists():
                    print(("▶ " if p==current else "  ")+pname(p))
            elif cmd == "select":
                matches = [p for p in all_playlists()
                           if arg.lower() in pname(p).lower()]
                if matches:
                    load_playlist(matches[0])
                    now()
                else:
                    print("Playlist not found.")
            elif cmd == "play":
                if ipc(["get_property","idle-active"]):
                    load_playlist(current)
                else:
                    ipc(["set_property","pause",False])
                now()
            elif cmd == "pause":
                ipc(["cycle","pause"])
                now()
            elif cmd == "next":
                ipc(["playlist-next","force"])
                time.sleep(.3)
                now()
            elif cmd == "prev":
                ipc(["playlist-prev","force"])
                time.sleep(.3)
                now()
            elif cmd == "stop":
                ipc(["stop"])
                print("⏹ Stopped.")
            elif cmd == "now":
                now()
            elif cmd == "shuffle":
                ipc(["playlist-shuffle"])
                print("🔀 Shuffled.")
            elif cmd == "queue":
                q = ipc(["get_property","playlist"]) or []
                for i,x in enumerate(q,1):
                    print(("▶ " if x.get("current") else "  ")+
                          str(i)+". "+str(x.get("title") or x.get("filename")))
            elif cmd == "volume":
                try:
                    v=max(0,min(100,int(arg)))
                    ipc(["set_property","volume",v])
                    print("🔊 Volume:",v)
                except ValueError:
                    print("Usage: volume 50")
            else:
                print("Unknown command. Type help.")
        except (KeyboardInterrupt,EOFError):
            ipc(["quit"])
            print("\nOST closed.")
            break

if __name__ == "__main__":
    main()
