#!/usr/bin/env python3
import os
from yt_dlp import YoutubeDL
from mutagen.easyid3 import EasyID3
from mutagen.id3 import ID3, APIC
import sys
import urllib.request


def sanitize_filename(name: str) -> str:
    """Remove problematic characters for filenames."""
    return "".join(c for c in name if c not in '\\/*?:"<>|').strip()


def download_audio(url, output_path, filename_template="%(title)s.%(ext)s"):
    ydl_opts = {
        "format": "best",
        "outtmpl": os.path.join(output_path, filename_template),
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }
        ],
        "quiet": False,
        "noplaylist": False,  # Handles playlists too
    }

    with YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
    return info


def embed_metadata(mp3_file, info):
    audio = EasyID3(mp3_file)
    audio["title"] = info.get("title", "")
    audio["artist"] = info.get("uploader", "")  # YouTube "artist" = channel
    audio.save()

    # Optional: embed thumbnail as album art
    thumb_url = info.get("thumbnail")
    if thumb_url:
        try:
            img_data = urllib.request.urlopen(thumb_url).read()
            id3 = ID3(mp3_file)
            id3.add(
                APIC(
                    encoding=3,
                    mime="image/jpeg",
                    type=3,  # cover front
                    desc="Cover",
                    data=img_data,
                )
            )
            id3.save()
        except Exception as e:
            print(f"⚠️  Warning: failed to embed artwork – {e}")


def main():
    if len(sys.argv) < 2:
        print("Usage: script.py <YouTube URL or playlist URL> [output directory]")
        sys.exit(1)

    url = sys.argv[1]

    # Use provided directory OR default to ./downloads
    if len(sys.argv) > 2:
        outdir = sys.argv[2]
    else:
        outdir = os.path.join(os.getcwd(), "downloads")

    os.makedirs(outdir, exist_ok=True)

    info = download_audio(url, outdir)

    # Handle playlist vs single
    entries = info.get("entries", [info])

    for idx, entry in enumerate(entries, start=1):
        title = sanitize_filename(entry.get("title", f"Track {idx}"))
        number = str(idx).zfill(2)  # 01, 02, 03...
        expected = os.path.join(outdir, f"{number} - {title}.mp3")

        # yt-dlp may have named the file differently — rename if needed
        downloaded_name = os.path.join(outdir, f"{title}.mp3")
        if os.path.isfile(downloaded_name):
            os.rename(downloaded_name, expected)

        if os.path.isfile(expected):
            embed_metadata(expected, entry)
            print(f"✅ Saved: {expected}")
        else:
            print(f"❌ File not found: {expected}")


if __name__ == "__main__":
    main()
