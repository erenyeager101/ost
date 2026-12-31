# OST — Open Soundtrack Terminal

A terminal-based music player for Linux.

Discover, stream, organise and play your favourite soundtracks without leaving your terminal.

## Features

### Playback
- MPV-powered audio playback
- YouTube streaming through yt-dlp
- Local music playback
- Play, pause, stop, next and previous
- Shuffle and volume controls
- Queue management and playback status

### CLI
- Interactive command-line interface
- YouTube music search
- Playlist creation and management
- Save tracks to playlists
- Favourite tracks management
- Local music library browser
- Seek and numbered queue playback

### Full-screen TUI
- Three-panel music player
- YouTube search
- Now Playing metadata and thumbnail artwork
- Audio visualizer
- Interactive playback queue
- Keyboard shortcuts and favourites

## Requirements
- Linux
- Python 3
- MPV
- yt-dlp
- Textual, Rich, NumPy and Pillow

## Installation

```bash
sudo apt update
sudo apt install mpv yt-dlp python3-venv
git clone https://github.com/erenyeager101/ost.git
cd ost
python3 -m venv .venv
.venv/bin/pip install textual rich numpy pillow
