import json
import math
import shutil
import subprocess
import uuid
from pathlib import Path

import httpx

from app.config import OUTPUT_DIR, UPLOAD_DIR, get_settings


def save_upload(file_bytes: bytes, filename: str) -> dict[str, str]:
    suffix = Path(filename).suffix or ".mp4"
    video_id = uuid.uuid4().hex
    target = UPLOAD_DIR / f"{video_id}{suffix}"
    target.write_bytes(file_bytes)
    return {"video_id": video_id, "path": str(target)}


def find_uploaded_video(video_id: str) -> Path:
    matches = list(UPLOAD_DIR.glob(f"{video_id}.*"))
    if not matches:
        raise FileNotFoundError("Uploaded video was not found.")
    return matches[0]


def find_uploaded_videos(video_ids: list[str]) -> list[Path]:
    return [find_uploaded_video(video_id) for video_id in video_ids]


def create_tts_audio(text: str, job_id: str, duration_seconds: int) -> Path:
    settings = get_settings()
    output = OUTPUT_DIR / f"{job_id}.mp3"

    if not settings.elevenlabs_api_key:
        create_silent_audio(output, duration_seconds)
        return output

    url = f"https://api.elevenlabs.io/v1/text-to-speech/{settings.elevenlabs_voice_id}"
    payload = {
        "text": text,
        "model_id": "eleven_multilingual_v2",
        "voice_settings": {
            "stability": 0.55,
            "similarity_boost": 0.85,
            "style": 0.05,
            "use_speaker_boost": True,
            "speed": 1.1,
        },
    }
    headers = {
        "xi-api-key": settings.elevenlabs_api_key,
        "content-type": "application/json",
        "accept": "audio/mpeg",
    }
    with httpx.Client(timeout=90) as client:
        response = client.post(url, headers=headers, json=payload)
        response.raise_for_status()
        output.write_bytes(response.content)
    return output


def create_silent_audio(output: Path, duration_seconds: int) -> None:
    ffmpeg = require_ffmpeg()
    command = [
        ffmpeg,
        "-y",
        "-f",
        "lavfi",
        "-i",
        "anullsrc=channel_layout=stereo:sample_rate=44100",
        "-t",
        str(duration_seconds),
        "-q:a",
        "9",
        "-acodec",
        "libmp3lame",
        str(output),
    ]
    subprocess.run(command, check=True, capture_output=True)


def create_srt(captions: list[str], duration_seconds: int, job_id: str) -> Path:
    output = OUTPUT_DIR / f"{job_id}.srt"
    captions = [caption.strip() for caption in captions if caption.strip()]
    if not captions:
        captions = ["살림핏 꿀팁", "저장하고 따라 해보세요"]

    segment = duration_seconds / len(captions)
    lines = []
    for index, caption in enumerate(captions, start=1):
        start = (index - 1) * segment
        end = min(index * segment, duration_seconds)
        lines.append(str(index))
        lines.append(f"{format_srt_time(start)} --> {format_srt_time(end)}")
        lines.append(caption)
        lines.append("")

    output.write_text("\n".join(lines), encoding="utf-8")
    return output


def render_video(video_ids: list[str], audio_path: Path, srt_path: Path, duration_seconds: int, job_id: str) -> Path:
    ffmpeg = require_ffmpeg()
    video_paths = find_uploaded_videos(video_ids)
    output = OUTPUT_DIR / f"{job_id}_final.mp4"
    subtitle_path = str(srt_path).replace("\\", "/").replace(":", "\\:")
    prepared_paths = [prepare_clip(path, job_id, index) for index, path in enumerate(video_paths)]
    concat_path = OUTPUT_DIR / f"{job_id}_concat.txt"
    concat_path.write_text("\n".join(f"file '{path.as_posix()}'" for path in prepared_paths), encoding="utf-8")

    command = [
        ffmpeg,
        "-y",
        "-stream_loop",
        "-1",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str(concat_path),
        "-i",
        str(audio_path),
        "-t",
        str(duration_seconds),
        "-vf",
        f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,subtitles='{subtitle_path}':force_style='FontName=Arial,FontSize=18,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=3,Outline=2,Shadow=0,Alignment=2,MarginV=120'",
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-shortest",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        str(output),
    ]
    subprocess.run(command, check=True, capture_output=True)
    return output


def prepare_clip(video_path: Path, job_id: str, index: int) -> Path:
    ffmpeg = require_ffmpeg()
    output = OUTPUT_DIR / f"{job_id}_clip_{index}.mp4"
    command = [
        ffmpeg,
        "-y",
        "-i",
        str(video_path),
        "-vf",
        "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920",
        "-an",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-pix_fmt",
        "yuv420p",
        str(output),
    ]
    subprocess.run(command, check=True, capture_output=True)
    return output


def extract_preview_frames(video_ids: list[str], job_id: str, frames_per_video: int = 3) -> list[Path]:
    ffmpeg = require_ffmpeg()
    frame_paths: list[Path] = []
    for index, video_path in enumerate(find_uploaded_videos(video_ids)):
        pattern = OUTPUT_DIR / f"{job_id}_video_{index}_frame_%02d.jpg"
        command = [
            ffmpeg,
            "-y",
            "-i",
            str(video_path),
            "-vf",
            "fps=1/3,scale=512:-1",
            "-frames:v",
            str(frames_per_video),
            str(pattern),
        ]
        subprocess.run(command, check=True, capture_output=True)
        frame_paths.extend(sorted(OUTPUT_DIR.glob(f"{job_id}_video_{index}_frame_*.jpg")))
    return frame_paths


def require_ffmpeg() -> str:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("FFmpeg was not found. Install FFmpeg and add it to PATH.")
    return ffmpeg


def format_srt_time(seconds: float) -> str:
    milliseconds = math.floor((seconds % 1) * 1000)
    total_seconds = math.floor(seconds)
    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    secs = total_seconds % 60
    return f"{hours:02}:{minutes:02}:{secs:02},{milliseconds:03}"


def write_job_manifest(job_id: str, payload: dict) -> Path:
    output = OUTPUT_DIR / f"{job_id}.json"
    output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return output
