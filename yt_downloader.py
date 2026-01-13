#!/usr/bin/env python3
"""
YouTube Video Downloader
========================
A feature-rich YouTube downloader supporting videos, shorts, playlists,
with options for quality, format, audio extraction, and more.

Requirements:
    pip install yt-dlp rich

Usage:
    python yt_downloader.py                  # Interactive mode
    python yt_downloader.py <url>            # Quick download with defaults
    python yt_downloader.py --help           # Show help
"""

import os
import sys
import argparse
import re
from pathlib import Path
from datetime import timedelta
from typing import Optional, Dict, Any, List, Callable

import yt_dlp

# Try to import rich for beautiful CLI, fallback to basic output
try:
    from rich.console import Console
    from rich.table import Table
    from rich.panel import Panel
    from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn, TimeRemainingColumn
    from rich.prompt import Prompt, Confirm, IntPrompt
    from rich.text import Text
    from rich.style import Style
    from rich import box
    RICH_AVAILABLE = True
except ImportError:
    RICH_AVAILABLE = False
    print("Note: Install 'rich' for a better experience: pip install rich")


# ============================================================================
# Console & Display Utilities
# ============================================================================

class Display:
    """Handles all display/output operations with rich fallback."""

    def __init__(self):
        self.console = Console() if RICH_AVAILABLE else None

    def print(self, message: str, style: str = None):
        if self.console:
            self.console.print(message, style=style)
        else:
            print(message)

    def print_error(self, message: str):
        if self.console:
            self.console.print(f"[bold red]Error:[/bold red] {message}")
        else:
            print(f"ERROR: {message}")

    def print_success(self, message: str):
        if self.console:
            self.console.print(f"[bold green]Success:[/bold green] {message}")
        else:
            print(f"SUCCESS: {message}")

    def print_warning(self, message: str):
        if self.console:
            self.console.print(f"[bold yellow]Warning:[/bold yellow] {message}")
        else:
            print(f"WARNING: {message}")

    def print_info(self, message: str):
        if self.console:
            self.console.print(f"[bold blue]Info:[/bold blue] {message}")
        else:
            print(f"INFO: {message}")

    def clear(self):
        os.system('cls' if os.name == 'nt' else 'clear')

    def show_banner(self):
        banner = """
╔═══════════════════════════════════════════════════════════════╗
║                                                               ║
║   ██╗   ██╗████████╗    ██████╗  ██████╗ ██╗    ██╗███╗   ██╗ ║
║   ╚██╗ ██╔╝╚══██╔══╝    ██╔══██╗██╔═══██╗██║    ██║████╗  ██║ ║
║    ╚████╔╝    ██║       ██║  ██║██║   ██║██║ █╗ ██║██╔██╗ ██║ ║
║     ╚██╔╝     ██║       ██║  ██║██║   ██║██║███╗██║██║╚██╗██║ ║
║      ██║      ██║       ██████╔╝╚██████╔╝╚███╔███╔╝██║ ╚████║ ║
║      ╚═╝      ╚═╝       ╚═════╝  ╚═════╝  ╚══╝╚══╝ ╚═╝  ╚═══╝ ║
║                                                               ║
║              YouTube Video & Shorts Downloader                ║
║                        v1.0.0                                 ║
╚═══════════════════════════════════════════════════════════════╝
"""
        if self.console:
            self.console.print(banner, style="bold cyan")
        else:
            print(banner)

    def show_menu(self, title: str, options: List[str]) -> int:
        """Display a menu and get user selection."""
        if self.console:
            self.console.print(f"\n[bold magenta]{title}[/bold magenta]")
            self.console.print("─" * 40)
            for i, option in enumerate(options, 1):
                self.console.print(f"  [bold cyan]{i}.[/bold cyan] {option}")
            self.console.print("─" * 40)

            while True:
                try:
                    choice = IntPrompt.ask(
                        "[bold yellow]Select option[/bold yellow]",
                        default=1
                    )
                    if 1 <= choice <= len(options):
                        return choice
                    self.print_error(f"Please enter a number between 1 and {len(options)}")
                except KeyboardInterrupt:
                    return -1
        else:
            print(f"\n{title}")
            print("─" * 40)
            for i, option in enumerate(options, 1):
                print(f"  {i}. {option}")
            print("─" * 40)

            while True:
                try:
                    choice = int(input("Select option [1]: ") or "1")
                    if 1 <= choice <= len(options):
                        return choice
                    print(f"Please enter a number between 1 and {len(options)}")
                except ValueError:
                    print("Please enter a valid number")
                except KeyboardInterrupt:
                    return -1

    def prompt(self, message: str, default: str = None) -> str:
        if self.console:
            return Prompt.ask(f"[bold yellow]{message}[/bold yellow]", default=default or "")
        else:
            result = input(f"{message} [{default or ''}]: ")
            return result if result else (default or "")

    def confirm(self, message: str, default: bool = True) -> bool:
        if self.console:
            return Confirm.ask(f"[bold yellow]{message}[/bold yellow]", default=default)
        else:
            response = input(f"{message} [{'Y/n' if default else 'y/N'}]: ").lower()
            if not response:
                return default
            return response in ('y', 'yes')

    def show_video_info(self, info: Dict[str, Any]):
        """Display video information in a nice format."""
        duration = str(timedelta(seconds=info.get('duration', 0)))
        view_count = f"{info.get('view_count', 0):,}"
        like_count = f"{info.get('like_count', 0):,}" if info.get('like_count') else "N/A"
        upload_date = info.get('upload_date', 'Unknown')
        if upload_date != 'Unknown' and len(upload_date) == 8:
            upload_date = f"{upload_date[:4]}-{upload_date[4:6]}-{upload_date[6:]}"

        if self.console:
            table = Table(box=box.ROUNDED, show_header=False, border_style="cyan")
            table.add_column("Property", style="bold yellow")
            table.add_column("Value", style="white")

            table.add_row("Title", info.get('title', 'Unknown')[:60])
            table.add_row("Channel", info.get('channel', info.get('uploader', 'Unknown')))
            table.add_row("Duration", duration)
            table.add_row("Views", view_count)
            table.add_row("Likes", like_count)
            table.add_row("Upload Date", upload_date)
            table.add_row("Video ID", info.get('id', 'Unknown'))

            # Check if it's a short
            is_short = info.get('duration', 0) <= 60 and 'shorts' in info.get('webpage_url', '')
            video_type = "[bold magenta]YouTube Short[/bold magenta]" if is_short else "Regular Video"
            table.add_row("Type", video_type)

            self.console.print(Panel(table, title="[bold green]Video Information[/bold green]", border_style="green"))
        else:
            print("\n" + "=" * 50)
            print("VIDEO INFORMATION")
            print("=" * 50)
            print(f"Title:       {info.get('title', 'Unknown')[:60]}")
            print(f"Channel:     {info.get('channel', info.get('uploader', 'Unknown'))}")
            print(f"Duration:    {duration}")
            print(f"Views:       {view_count}")
            print(f"Likes:       {like_count}")
            print(f"Upload Date: {upload_date}")
            print(f"Video ID:    {info.get('id', 'Unknown')}")
            print("=" * 50)

    def show_formats_table(self, formats: List[Dict]):
        """Display available formats in a table."""
        if self.console:
            table = Table(title="Available Formats", box=box.ROUNDED)
            table.add_column("ID", style="cyan")
            table.add_column("Extension", style="green")
            table.add_column("Resolution", style="yellow")
            table.add_column("FPS", style="magenta")
            table.add_column("Size", style="blue")
            table.add_column("Note", style="white")

            for fmt in formats[:20]:  # Limit to 20 formats
                format_id = fmt.get('format_id', 'N/A')
                ext = fmt.get('ext', 'N/A')
                resolution = fmt.get('resolution', 'N/A')
                fps = str(fmt.get('fps', 'N/A'))
                filesize = fmt.get('filesize') or fmt.get('filesize_approx')
                size_str = f"{filesize / 1024 / 1024:.1f} MB" if filesize else "N/A"
                note = fmt.get('format_note', '')[:20]

                table.add_row(format_id, ext, resolution, fps, size_str, note)

            self.console.print(table)
        else:
            print("\nAvailable Formats (top 20):")
            print("-" * 80)
            for fmt in formats[:20]:
                print(f"ID: {fmt.get('format_id', 'N/A'):8} | "
                      f"Ext: {fmt.get('ext', 'N/A'):5} | "
                      f"Res: {fmt.get('resolution', 'N/A'):12} | "
                      f"Note: {fmt.get('format_note', '')[:20]}")
            print("-" * 80)


# ============================================================================
# Utility Functions
# ============================================================================

def sanitize_filename(name: str, max_length: int = 50) -> str:
    """Sanitize a string for use as a folder/file name."""
    if not name:
        return 'Unknown'
    # Remove/replace invalid characters
    sanitized = re.sub(r'[<>:"/\\|?*]', '_', name)
    # Remove leading/trailing spaces and dots
    sanitized = sanitized.strip('. ')
    # Truncate to max length
    return sanitized[:max_length] if sanitized else 'Unknown'


# ============================================================================
# Download Configuration
# ============================================================================

class DownloadConfig:
    """Configuration options for downloads."""

    # Quality presets - flexible fallbacks for different client formats
    QUALITY_PRESETS = {
        'best': 'bestvideo+bestaudio/best',
        'best_any': 'bestvideo+bestaudio/best',
        '2160p': 'bestvideo[height<=2160]+bestaudio/best[height<=2160]/best',
        '1440p': 'bestvideo[height<=1440]+bestaudio/best[height<=1440]/best',
        '1080p': 'bestvideo[height<=1080]+bestaudio/best[height<=1080]/best',
        '720p': 'bestvideo[height<=720]+bestaudio/best[height<=720]/best',
        '480p': 'bestvideo[height<=480]+bestaudio/best[height<=480]/best',
        '360p': 'bestvideo[height<=360]+bestaudio/best[height<=360]/best',
        'worst': 'worstvideo+worstaudio/worst',
    }

    AUDIO_PRESETS = {
        'best_audio': 'bestaudio[ext=m4a]/bestaudio',
        'mp3_320': 'bestaudio/best',
        'mp3_192': 'bestaudio/best',
        'mp3_128': 'bestaudio/best',
    }

    def __init__(self):
        self.output_path: str = "./downloads"
        self.format: str = self.QUALITY_PRESETS['best']
        self.audio_only: bool = False
        self.audio_format: str = 'mp3'
        self.audio_quality: str = '192'
        self.download_subtitles: bool = False
        self.subtitle_lang: str = 'en'
        self.download_thumbnail: bool = False
        self.embed_thumbnail: bool = False
        self.embed_metadata: bool = True
        self.filename_template: str = '%(title)s.%(ext)s'
        self.playlist_items: Optional[str] = None  # e.g., "1-5" for first 5
        self.rate_limit: Optional[str] = None  # e.g., "1M" for 1MB/s
        self.proxy: Optional[str] = None
        self.cookies_file: Optional[str] = None
        self.sponsorblock: bool = False

    def build_output_path(self, channel: str, is_playlist: bool = False,
                          playlist_name: str = None) -> str:
        """Build organized output path based on channel and content type.

        Structure:
        downloads/
        └── ChannelName/
            ├── audio/
            │   ├── singles/
            │   └── playlists/PlaylistName/
            └── video/
                ├── singles/
                └── playlists/PlaylistName/
        """
        base = "./downloads"
        channel_safe = sanitize_filename(channel)
        media_type = "audio" if self.audio_only else "video"

        if is_playlist and playlist_name:
            playlist_safe = sanitize_filename(playlist_name)
            return os.path.join(base, channel_safe, media_type, "playlists", playlist_safe)
        else:
            return os.path.join(base, channel_safe, media_type, "singles")

    def get_ydl_opts(self, progress_hook: Callable = None) -> Dict[str, Any]:
        """Generate yt-dlp options dictionary."""
        opts = {
            'outtmpl': os.path.join(self.output_path, self.filename_template),
            'format': self.format,
            'merge_output_format': 'mp4',
            'ignoreerrors': False,  # Raise errors so we can handle them
            'no_warnings': True,  # Suppress non-critical warnings
            'quiet': True,  # Suppress verbose output
            'noprogress': True if progress_hook else False,
            'extract_flat': False,
            # Let yt-dlp choose the best client automatically
        }

        # Progress hooks
        if progress_hook:
            opts['progress_hooks'] = [progress_hook]

        # Audio-only options
        if self.audio_only:
            opts['format'] = 'bestaudio/best'
            opts['postprocessors'] = [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': self.audio_format,
                'preferredquality': self.audio_quality,
            }]

        # Metadata embedding
        if self.embed_metadata:
            opts.setdefault('postprocessors', []).append({
                'key': 'FFmpegMetadata',
                'add_metadata': True,
            })

        # Thumbnail options
        if self.download_thumbnail:
            opts['writethumbnail'] = True

        if self.embed_thumbnail and self.audio_only:
            opts.setdefault('postprocessors', []).append({
                'key': 'EmbedThumbnail',
            })

        # Subtitle options
        if self.download_subtitles:
            opts['writesubtitles'] = True
            opts['writeautomaticsub'] = True
            opts['subtitleslangs'] = [self.subtitle_lang, 'en']
            opts['subtitlesformat'] = 'srt/vtt/best'

        # Playlist handling
        if self.playlist_items:
            opts['playlist_items'] = self.playlist_items

        # Rate limiting
        if self.rate_limit:
            opts['ratelimit'] = self.parse_rate_limit(self.rate_limit)

        # Proxy
        if self.proxy:
            opts['proxy'] = self.proxy

        # Cookies
        if self.cookies_file and os.path.exists(self.cookies_file):
            opts['cookiefile'] = self.cookies_file

        # SponsorBlock
        if self.sponsorblock:
            opts.setdefault('postprocessors', []).append({
                'key': 'SponsorBlock',
            })
            opts.setdefault('postprocessors', []).append({
                'key': 'ModifyChapters',
                'remove_sponsor_segments': ['sponsor', 'selfpromo', 'interaction'],
            })

        return opts

    @staticmethod
    def parse_rate_limit(rate: str) -> int:
        """Parse rate limit string to bytes per second."""
        rate = rate.upper()
        multipliers = {'K': 1024, 'M': 1024*1024, 'G': 1024*1024*1024}
        for suffix, mult in multipliers.items():
            if rate.endswith(suffix):
                return int(float(rate[:-1]) * mult)
        return int(rate)


# ============================================================================
# YouTube Downloader Core
# ============================================================================

class YouTubeDownloader:
    """Core downloader class."""

    def __init__(self, display: Display, config: DownloadConfig):
        self.display = display
        self.config = config
        self.current_progress = None
        self.current_task = None

    def is_valid_url(self, url: str) -> bool:
        """Check if URL is a valid YouTube URL."""
        patterns = [
            r'(https?://)?(www\.)?youtube\.com/watch\?v=[\w-]+',
            r'(https?://)?(www\.)?youtube\.com/shorts/[\w-]+',
            r'(https?://)?(www\.)?youtu\.be/[\w-]+',
            r'(https?://)?(www\.)?youtube\.com/playlist\?list=[\w-]+',
            r'(https?://)?(www\.)?youtube\.com/@[\w-]+',
            r'(https?://)?(www\.)?youtube\.com/channel/[\w-]+',
        ]
        return any(re.match(pattern, url) for pattern in patterns)

    def extract_info(self, url: str, download: bool = False) -> Optional[Dict]:
        """Extract video information without downloading."""
        opts = {
            'quiet': True,
            'no_warnings': True,
            'extract_flat': 'in_playlist' if 'playlist' in url.lower() else False,
        }

        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                return ydl.extract_info(url, download=download)
        except Exception as e:
            self.display.print_error(f"Failed to extract info: {e}")
            return None

    def _progress_hook(self, d: Dict):
        """Handle download progress updates."""
        if not RICH_AVAILABLE or not self.current_progress:
            # Fallback progress display
            if d['status'] == 'downloading':
                percent = d.get('_percent_str', 'N/A')
                speed = d.get('_speed_str', 'N/A')
                eta = d.get('_eta_str', 'N/A')
                print(f"\rDownloading: {percent} | Speed: {speed} | ETA: {eta}    ", end='')
            elif d['status'] == 'finished':
                print(f"\nDownload complete, processing...")
            return

        if d['status'] == 'downloading':
            total = d.get('total_bytes') or d.get('total_bytes_estimate') or 0
            downloaded = d.get('downloaded_bytes', 0)

            if self.current_task and total > 0:
                self.current_progress.update(self.current_task, completed=downloaded, total=total)

        elif d['status'] == 'finished':
            if self.current_task:
                total = d.get('total_bytes') or d.get('total_bytes_estimate') or 100
                self.current_progress.update(self.current_task, completed=total, total=total)

    def download(self, url: str) -> bool:
        """Download a video/playlist."""
        # Ensure output directory exists
        os.makedirs(self.config.output_path, exist_ok=True)

        opts = self.config.get_ydl_opts(progress_hook=self._progress_hook)

        try:
            result = 1  # Assume failure
            if RICH_AVAILABLE:
                with Progress(
                    SpinnerColumn(),
                    TextColumn("[bold blue]{task.description}"),
                    BarColumn(bar_width=40),
                    TaskProgressColumn(),
                    TextColumn("[bold green]{task.fields[status]}"),
                    TimeRemainingColumn(),
                    console=self.display.console,
                ) as progress:
                    self.current_progress = progress
                    self.current_task = progress.add_task(
                        "Downloading...",
                        total=100,
                        status="Starting..."
                    )

                    with yt_dlp.YoutubeDL(opts) as ydl:
                        result = ydl.download([url])

                    if result == 0:
                        progress.update(self.current_task, status="Complete!")
                    else:
                        progress.update(self.current_task, status="Failed!")
            else:
                with yt_dlp.YoutubeDL(opts) as ydl:
                    result = ydl.download([url])
                print()  # New line after progress

            # Check if download actually succeeded (0 = success)
            if result == 0:
                self.display.print_success(f"Downloaded to: {self.config.output_path}")
                return True
            else:
                self.display.print_error("Download failed - no file was saved")
                return False

        except yt_dlp.utils.DownloadError as e:
            self.display.print_error(f"Download failed: {e}")
            return False
        except Exception as e:
            self.display.print_error(f"Unexpected error: {e}")
            return False
        finally:
            self.current_progress = None
            self.current_task = None

    def download_batch(self, urls: List[str]) -> Dict[str, bool]:
        """Download multiple videos, organizing by channel."""
        results = {}
        total = len(urls)

        for i, url in enumerate(urls, 1):
            self.display.print_info(f"Processing {i}/{total}: {url[:50]}...")

            # Extract info to get channel name for organized path
            info = self.extract_info(url)
            if info:
                channel = info.get('channel', info.get('uploader', 'Unknown Channel'))
                self.config.output_path = self.config.build_output_path(
                    channel=channel,
                    is_playlist=False
                )
                self.display.print_info(f"  → {self.config.output_path}")

            results[url] = self.download(url)

        # Reset path after batch
        self.config.output_path = "./downloads"

        # Summary
        success = sum(1 for v in results.values() if v)
        self.display.print(f"\n{'='*50}")
        self.display.print_success(f"Completed: {success}/{total} downloads successful")

        return results


# ============================================================================
# Interactive Menu System
# ============================================================================

class InteractiveMenu:
    """Interactive menu system for the downloader."""

    def __init__(self):
        self.display = Display()
        self.config = DownloadConfig()
        self.downloader = YouTubeDownloader(self.display, self.config)

    def run(self):
        """Run the interactive menu."""
        self.display.clear()
        self.display.show_banner()

        while True:
            choice = self.display.show_menu("Main Menu", [
                "Download Video/Short",
                "Download Audio Only",
                "Download Playlist",
                "Batch Download (from file)",
                "Settings",
                "Exit"
            ])

            if choice == -1 or choice == 6:
                self.display.print("\nGoodbye!", style="bold cyan")
                break
            elif choice == 1:
                self.download_video_menu()
            elif choice == 2:
                self.download_audio_menu()
            elif choice == 3:
                self.download_playlist_menu()
            elif choice == 4:
                self.batch_download_menu()
            elif choice == 5:
                self.settings_menu()

    def download_video_menu(self):
        """Handle video download."""
        self.display.print("\n[bold cyan]═══ Download Video/Short ═══[/bold cyan]" if RICH_AVAILABLE else "\n=== Download Video/Short ===")

        url = self.display.prompt("Enter YouTube URL")
        if not url:
            return

        if not self.downloader.is_valid_url(url):
            self.display.print_error("Invalid YouTube URL")
            return

        # Fetch video info
        self.display.print_info("Fetching video information...")
        info = self.downloader.extract_info(url)

        if not info:
            return

        # Display video info
        self.display.show_video_info(info)

        # Quality selection
        quality_choice = self.display.show_menu("Select Quality", [
            "Best Quality (MP4, up to 4K)",
            "1080p Full HD",
            "720p HD",
            "480p SD",
            "360p Low",
            "Worst Quality (save data)",
            "Show all formats & choose manually"
        ])

        quality_map = {
            1: 'best',
            2: '1080p',
            3: '720p',
            4: '480p',
            5: '360p',
            6: 'worst',
        }

        if quality_choice == 7:
            # Show all formats
            formats = info.get('formats', [])
            self.display.show_formats_table(formats)
            format_id = self.display.prompt("Enter format ID (or press Enter for best)")
            if format_id:
                self.config.format = format_id
            else:
                self.config.format = DownloadConfig.QUALITY_PRESETS['best']
        elif quality_choice in quality_map:
            self.config.format = DownloadConfig.QUALITY_PRESETS[quality_map[quality_choice]]

        self.config.audio_only = False

        # Extract channel name and set organized output path
        channel_name = info.get('channel', info.get('uploader', 'Unknown Channel'))
        self.config.output_path = self.config.build_output_path(
            channel=channel_name,
            is_playlist=False
        )
        self.config.filename_template = '%(title)s.%(ext)s'

        # Show path and confirm download
        self.display.print_info(f"Save to: {self.config.output_path}")
        if self.display.confirm("Start download?"):
            self.downloader.download(url)

        # Reset to defaults
        self.config.output_path = "./downloads"
        self.config.filename_template = '%(title)s.%(ext)s'

    def download_audio_menu(self):
        """Handle audio-only download."""
        self.display.print("\n[bold cyan]═══ Download Audio Only ═══[/bold cyan]" if RICH_AVAILABLE else "\n=== Download Audio Only ===")

        url = self.display.prompt("Enter YouTube URL")
        if not url:
            return

        if not self.downloader.is_valid_url(url):
            self.display.print_error("Invalid YouTube URL")
            return

        # Fetch video info for channel name
        self.display.print_info("Fetching video information...")
        info = self.downloader.extract_info(url)
        if not info:
            return

        # Display video info
        self.display.show_video_info(info)

        # Audio format selection
        format_choice = self.display.show_menu("Select Audio Format", [
            "MP3 (most compatible)",
            "M4A/AAC (better quality)",
            "OPUS (smallest size)",
            "FLAC (lossless)",
            "WAV (uncompressed)"
        ])

        format_map = {1: 'mp3', 2: 'm4a', 3: 'opus', 4: 'flac', 5: 'wav'}
        self.config.audio_format = format_map.get(format_choice, 'mp3')

        # Quality selection
        quality_choice = self.display.show_menu("Select Audio Quality", [
            "320 kbps (Best)",
            "256 kbps (High)",
            "192 kbps (Good)",
            "128 kbps (Standard)",
            "96 kbps (Low)"
        ])

        quality_map = {1: '320', 2: '256', 3: '192', 4: '128', 5: '96'}
        self.config.audio_quality = quality_map.get(quality_choice, '192')

        self.config.audio_only = True

        # Thumbnail embedding for audio
        self.config.embed_thumbnail = self.display.confirm("Embed thumbnail in audio file?", default=True)

        # Extract channel name and set organized output path
        channel_name = info.get('channel', info.get('uploader', 'Unknown Channel'))
        self.config.output_path = self.config.build_output_path(
            channel=channel_name,
            is_playlist=False
        )
        self.config.filename_template = '%(title)s.%(ext)s'

        # Show path and confirm download
        self.display.print_info(f"Save to: {self.config.output_path}")
        if self.display.confirm("Start download?"):
            self.downloader.download(url)

        # Reset to defaults
        self.config.output_path = "./downloads"
        self.config.filename_template = '%(title)s.%(ext)s'
        self.config.audio_only = False

    def download_playlist_menu(self):
        """Handle playlist download."""
        self.display.print("\n[bold cyan]═══ Download Playlist ═══[/bold cyan]" if RICH_AVAILABLE else "\n=== Download Playlist ===")

        url = self.display.prompt("Enter Playlist URL")
        if not url:
            return

        # Fetch playlist info
        self.display.print_info("Fetching playlist information...")

        with yt_dlp.YoutubeDL({'quiet': True, 'extract_flat': True}) as ydl:
            try:
                info = ydl.extract_info(url, download=False)
            except Exception as e:
                self.display.print_error(f"Failed to fetch playlist: {e}")
                return

        if not info:
            return

        entries = info.get('entries', [])
        playlist_title = info.get('title', 'Unknown Playlist')
        video_count = len(entries)

        self.display.print_info(f"Playlist: {playlist_title}")
        self.display.print_info(f"Videos: {video_count}")

        # Range selection
        range_choice = self.display.show_menu("Download Range", [
            "Download all videos",
            "Download first N videos",
            "Download specific range",
            "Download specific videos"
        ])

        if range_choice == 2:
            n = self.display.prompt("How many videos?", "5")
            self.config.playlist_items = f"1:{n}"
        elif range_choice == 3:
            start = self.display.prompt("Start from video #", "1")
            end = self.display.prompt("End at video #", str(video_count))
            self.config.playlist_items = f"{start}:{end}"
        elif range_choice == 4:
            items = self.display.prompt("Enter video numbers (comma-separated)", "1,2,3")
            self.config.playlist_items = items
        else:
            self.config.playlist_items = None

        # Video or audio
        media_choice = self.display.show_menu("Download Type", [
            "Video (MP4)",
            "Audio Only (MP3)"
        ])

        self.config.audio_only = (media_choice == 2)
        if self.config.audio_only:
            self.config.audio_format = 'mp3'
            self.config.audio_quality = '192'
        else:
            self.config.format = DownloadConfig.QUALITY_PRESETS['1080p']

        # Get channel name from playlist info or first entry
        channel_name = info.get('channel', info.get('uploader'))
        if not channel_name and entries and len(entries) > 0:
            first_entry = entries[0]
            if first_entry:
                channel_name = first_entry.get('channel', first_entry.get('uploader', 'Unknown Channel'))
        channel_name = channel_name or 'Unknown Channel'

        # Build organized output path
        self.config.output_path = self.config.build_output_path(
            channel=channel_name,
            is_playlist=True,
            playlist_name=playlist_title
        )
        self.config.filename_template = '%(playlist_index)s - %(title)s.%(ext)s'

        # Show path and confirm download
        self.display.print_info(f"Save to: {self.config.output_path}")
        if self.display.confirm("Start download?"):
            self.downloader.download(url)

        # Reset to defaults
        self.config.filename_template = '%(title)s.%(ext)s'
        self.config.output_path = "./downloads"
        self.config.audio_only = False
        self.config.playlist_items = None

    def batch_download_menu(self):
        """Handle batch downloads from file."""
        self.display.print("\n[bold cyan]═══ Batch Download ═══[/bold cyan]" if RICH_AVAILABLE else "\n=== Batch Download ===")

        file_path = self.display.prompt("Enter path to file with URLs (one per line)", "urls.txt")

        if not os.path.exists(file_path):
            self.display.print_error(f"File not found: {file_path}")
            return

        with open(file_path, 'r') as f:
            urls = [line.strip() for line in f if line.strip() and not line.startswith('#')]

        if not urls:
            self.display.print_error("No valid URLs found in file")
            return

        self.display.print_info(f"Found {len(urls)} URLs")

        # Video or audio
        media_choice = self.display.show_menu("Download Type", [
            "Video (Best quality MP4)",
            "Audio Only (MP3 192kbps)"
        ])

        self.config.audio_only = (media_choice == 2)
        if self.config.audio_only:
            self.config.audio_format = 'mp3'
            self.config.audio_quality = '192'

        if self.display.confirm(f"Start downloading {len(urls)} videos?"):
            self.downloader.download_batch(urls)

    def settings_menu(self):
        """Settings configuration menu."""
        while True:
            self.display.print("\n[bold cyan]═══ Settings ═══[/bold cyan]" if RICH_AVAILABLE else "\n=== Settings ===")

            # Show current settings
            if RICH_AVAILABLE:
                table = Table(box=box.ROUNDED, show_header=False)
                table.add_column("Setting", style="yellow")
                table.add_column("Value", style="green")
                table.add_row("Output Directory", self.config.output_path)
                table.add_row("Embed Metadata", str(self.config.embed_metadata))
                table.add_row("Download Subtitles", str(self.config.download_subtitles))
                table.add_row("Subtitle Language", self.config.subtitle_lang)
                table.add_row("Download Thumbnail", str(self.config.download_thumbnail))
                table.add_row("SponsorBlock", str(self.config.sponsorblock))
                table.add_row("Rate Limit", self.config.rate_limit or "None")
                self.display.console.print(table)

            choice = self.display.show_menu("Configure", [
                "Change output directory",
                "Toggle metadata embedding",
                "Toggle subtitle download",
                "Change subtitle language",
                "Toggle thumbnail download",
                "Toggle SponsorBlock (remove sponsors)",
                "Set rate limit",
                "Set cookies file (for age-restricted/private)",
                "Back to main menu"
            ])

            if choice == -1 or choice == 9:
                break
            elif choice == 1:
                new_path = self.display.prompt("Enter output directory", self.config.output_path)
                self.config.output_path = new_path
                self.display.print_success(f"Output directory set to: {new_path}")
            elif choice == 2:
                self.config.embed_metadata = not self.config.embed_metadata
                self.display.print_success(f"Metadata embedding: {'ON' if self.config.embed_metadata else 'OFF'}")
            elif choice == 3:
                self.config.download_subtitles = not self.config.download_subtitles
                self.display.print_success(f"Subtitle download: {'ON' if self.config.download_subtitles else 'OFF'}")
            elif choice == 4:
                lang = self.display.prompt("Enter subtitle language code", "en")
                self.config.subtitle_lang = lang
                self.display.print_success(f"Subtitle language set to: {lang}")
            elif choice == 5:
                self.config.download_thumbnail = not self.config.download_thumbnail
                self.display.print_success(f"Thumbnail download: {'ON' if self.config.download_thumbnail else 'OFF'}")
            elif choice == 6:
                self.config.sponsorblock = not self.config.sponsorblock
                self.display.print_success(f"SponsorBlock: {'ON' if self.config.sponsorblock else 'OFF'}")
            elif choice == 7:
                limit = self.display.prompt("Enter rate limit (e.g., 1M, 500K) or empty for none", "")
                self.config.rate_limit = limit if limit else None
                self.display.print_success(f"Rate limit: {limit or 'None'}")
            elif choice == 8:
                cookies = self.display.prompt("Enter path to cookies.txt file", "")
                if cookies and os.path.exists(cookies):
                    self.config.cookies_file = cookies
                    self.display.print_success(f"Cookies file set to: {cookies}")
                elif cookies:
                    self.display.print_error(f"File not found: {cookies}")


# ============================================================================
# Command Line Interface
# ============================================================================

def parse_args():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="YouTube Video & Shorts Downloader",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s                                    Interactive mode
  %(prog)s https://youtube.com/shorts/xyz     Quick download (best quality)
  %(prog)s -a URL                             Download audio only
  %(prog)s -q 720p URL                        Download in 720p
  %(prog)s -o ~/Videos URL                    Custom output directory
  %(prog)s --batch urls.txt                   Batch download from file
        """
    )

    parser.add_argument('url', nargs='?', help='YouTube URL to download')
    parser.add_argument('-a', '--audio', action='store_true', help='Download audio only (MP3)')
    parser.add_argument('-q', '--quality', choices=['best', '2160p', '1440p', '1080p', '720p', '480p', '360p', 'worst'],
                        default='best', help='Video quality (default: best)')
    parser.add_argument('-o', '--output', default='./downloads', help='Output directory')
    parser.add_argument('-f', '--format', help='Specific format code (overrides quality)')
    parser.add_argument('--audio-format', choices=['mp3', 'm4a', 'opus', 'flac', 'wav'],
                        default='mp3', help='Audio format when using -a')
    parser.add_argument('--audio-quality', choices=['320', '256', '192', '128', '96'],
                        default='192', help='Audio quality in kbps')
    parser.add_argument('--batch', metavar='FILE', help='Download URLs from file')
    parser.add_argument('--subs', action='store_true', help='Download subtitles')
    parser.add_argument('--thumb', action='store_true', help='Download thumbnail')
    parser.add_argument('--sponsorblock', action='store_true', help='Remove sponsor segments')
    parser.add_argument('--info', action='store_true', help='Show video info without downloading')
    parser.add_argument('--formats', action='store_true', help='List available formats')
    parser.add_argument('--rate-limit', metavar='RATE', help='Rate limit (e.g., 1M, 500K)')
    parser.add_argument('--cookies', metavar='FILE', help='Cookies file for authentication')

    return parser.parse_args()


def main():
    """Main entry point."""
    args = parse_args()

    display = Display()
    config = DownloadConfig()

    # Apply command line arguments to config
    config.output_path = args.output
    config.audio_only = args.audio
    config.audio_format = args.audio_format
    config.audio_quality = args.audio_quality
    config.download_subtitles = args.subs
    config.download_thumbnail = args.thumb
    config.sponsorblock = args.sponsorblock
    config.rate_limit = args.rate_limit
    config.cookies_file = args.cookies

    if args.format:
        config.format = args.format
    else:
        config.format = DownloadConfig.QUALITY_PRESETS.get(args.quality, 'best')

    downloader = YouTubeDownloader(display, config)

    # Handle batch downloads
    if args.batch:
        if not os.path.exists(args.batch):
            display.print_error(f"Batch file not found: {args.batch}")
            sys.exit(1)

        with open(args.batch, 'r') as f:
            urls = [line.strip() for line in f if line.strip() and not line.startswith('#')]

        if not urls:
            display.print_error("No valid URLs in batch file")
            sys.exit(1)

        display.print_info(f"Starting batch download of {len(urls)} URLs...")
        results = downloader.download_batch(urls)
        sys.exit(0 if all(results.values()) else 1)

    # Handle single URL
    if args.url:
        if not downloader.is_valid_url(args.url):
            display.print_error("Invalid YouTube URL")
            sys.exit(1)

        # Extract info for channel name and display
        info = downloader.extract_info(args.url)
        if not info:
            display.print_error("Failed to fetch video information")
            sys.exit(1)

        # Info only mode
        if args.info or args.formats:
            display.show_video_info(info)
            if args.formats:
                display.show_formats_table(info.get('formats', []))
            sys.exit(0)

        # Set organized output path
        channel = info.get('channel', info.get('uploader', 'Unknown Channel'))
        is_playlist = 'playlist' in args.url.lower() or 'list=' in args.url.lower()

        if is_playlist:
            playlist_name = info.get('title', 'Unknown Playlist')
            config.output_path = config.build_output_path(
                channel=channel,
                is_playlist=True,
                playlist_name=playlist_name
            )
            config.filename_template = '%(playlist_index)s - %(title)s.%(ext)s'
        else:
            config.output_path = config.build_output_path(
                channel=channel,
                is_playlist=False
            )

        display.print_info(f"Save to: {config.output_path}")

        # Download
        success = downloader.download(args.url)
        sys.exit(0 if success else 1)

    # Interactive mode
    menu = InteractiveMenu()
    try:
        menu.run()
    except KeyboardInterrupt:
        display.print("\n\nInterrupted by user. Goodbye!", style="bold yellow" if RICH_AVAILABLE else None)
        sys.exit(0)


if __name__ == "__main__":
    main()
