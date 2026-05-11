import uuid

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import OUTPUT_DIR, STATIC_DIR, ensure_directories
from app.media import create_srt, create_tts_audio, render_video, save_upload, write_job_manifest
from app.models import AnalyzeRequest, RenderRequest, ScriptRequest
from app.script_generator import generate_script
from app.video_analyzer import analyze_video


ensure_directories()

app = FastAPI(title="Salimfit AI Shorts MVP")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.post("/api/upload")
async def upload_video(file: UploadFile = File(...)) -> dict[str, str]:
    if not file.content_type or not file.content_type.startswith("video/"):
        raise HTTPException(status_code=400, detail="영상 파일을 업로드해주세요.")
    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(status_code=400, detail="빈 파일은 업로드할 수 없습니다.")
    return save_upload(file_bytes, file.filename or "video.mp4")


@app.post("/api/upload-many")
async def upload_videos(files: list[UploadFile] = File(...)) -> dict[str, list[str]]:
    if not files:
        raise HTTPException(status_code=400, detail="영상 파일을 업로드해주세요.")

    video_ids = []
    for file in files:
        if not file.content_type or not file.content_type.startswith("video/"):
            raise HTTPException(status_code=400, detail="영상 파일만 업로드할 수 있습니다.")
        file_bytes = await file.read()
        if not file_bytes:
            raise HTTPException(status_code=400, detail="빈 파일은 업로드할 수 없습니다.")
        saved = save_upload(file_bytes, file.filename or "video.mp4")
        video_ids.append(saved["video_id"])

    return {"video_ids": video_ids}


@app.post("/api/analyze-video")
def create_video_analysis(request: AnalyzeRequest):
    return analyze_video(request)


@app.post("/api/script")
def create_script(request: ScriptRequest):
    return generate_script(request)


@app.post("/api/render")
def create_render(request: RenderRequest) -> dict[str, str]:
    job_id = uuid.uuid4().hex
    try:
        audio_path = create_tts_audio(request.tts_script, job_id, request.duration_seconds)
        srt_path = create_srt(request.captions, request.duration_seconds, job_id)
        video_path = render_video(request.video_ids, audio_path, srt_path, request.duration_seconds, job_id)
        write_job_manifest(
            job_id,
            {
                "video_ids": request.video_ids,
                "tts_script": request.tts_script,
                "captions": request.captions,
                "duration_seconds": request.duration_seconds,
                "audio": str(audio_path),
                "srt": str(srt_path),
                "video": str(video_path),
            },
        )
    except Exception as error:
        raise HTTPException(status_code=500, detail=str(error)) from error

    return {
        "job_id": job_id,
        "download_url": f"/api/download/{video_path.name}",
        "subtitle_url": f"/api/download/{srt_path.name}",
    }


@app.get("/api/download/{filename}")
def download(filename: str) -> FileResponse:
    target = OUTPUT_DIR / filename
    if not target.exists():
        raise HTTPException(status_code=404, detail="파일을 찾을 수 없습니다.")
    return FileResponse(target, filename=filename)
