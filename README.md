# YT Downloader

A feature-rich YouTube video and Shorts downloader with organized folder structure, built with yt-dlp and rich terminal UI.

## Features

| Feature | Description |
|---------|-------------|
| Video Download | Regular videos and Shorts in any quality (360p to 4K) |
| Audio Extraction | MP3, M4A, OPUS, FLAC, WAV with quality selection |
| Playlist Support | Full or partial playlist downloads |
| Batch Downloads | Download multiple URLs from a text file |
| Organized Folders | Auto-organized by Channel > Media Type > Singles/Playlists |
| Subtitles | Download auto-generated or manual subtitles |
| Thumbnails | Download or embed thumbnails |
| SponsorBlock | Remove sponsor segments automatically |
| Rate Limiting | Control download speed |

## Installation

```bash
pip install yt-dlp rich
```

- **yt-dlp**: Core YouTube downloading library (required)
- **rich**: Beautiful terminal UI with progress bars, tables, menus (optional but recommended)

## Usage

### Interactive Mode (Recommended)
```bash
python yt_downloader.py
```

### Command Line
```bash
# Quick download
python yt_downloader.py "https://youtube.com/shorts/VIDEO_ID"

# Audio only
python yt_downloader.py -a "URL"

# Specific quality
python yt_downloader.py -q 720p "URL"

# Batch download
python yt_downloader.py --batch urls.txt

# Show video info
python yt_downloader.py --info "URL"

# List available formats
python yt_downloader.py --formats "URL"
```

## Download Folder Organization

Downloads are automatically organized by channel, media type, and content type:

```
downloads/
├── Channel Name 1/
│   ├── audio/
│   │   ├── singles/              # Audio from individual videos
│   │   │   └── video_title.mp3
│   │   └── playlists/
│   │       └── Playlist Name/
│   │           ├── 01 - song1.mp3
│   │           └── 02 - song2.mp3
│   └── video/
│       ├── singles/              # Individual videos
│       │   └── video_title.mp4
│       └── playlists/
│           └── Playlist Name/
│               ├── 01 - video1.mp4
│               └── 02 - video2.mp4
```

## Troubleshooting

### "Requested format is not available"
- Use option 7 to list available formats
- Choose a format ID that's actually listed
- Try a different quality preset

### Update yt-dlp
```bash
pip install --upgrade yt-dlp
```

## License

MIT License
