import base64
import json
import uuid

from openai import OpenAI

from app.config import get_settings
from app.media import extract_preview_frames
from app.models import AnalyzeRequest, VideoAnalysis


CONTENT_TYPES = [
    "청소 꿀팁",
    "주방 꿀팁",
    "수납 꿀팁",
    "보관 꿀팁",
    "생활 꿀팁",
    "살림템 소개",
]


def fallback_analysis(request: AnalyzeRequest, reason: str = "") -> VideoAnalysis:
    return VideoAnalysis(
        topic="살림 꿀팁",
        content_type="생활 꿀팁",
        scene_description=(
            "업로드한 영상의 핵심 장면을 순서대로 사용합니다. "
            "문제 장면 → 방법 설명 → 과정 장면 → 결과 장면 → 저장 유도 흐름으로 구성하세요."
        ),
        recommended_duration_seconds=request.duration_seconds,
        notes=reason or "자동 분석을 위해서는 OpenAI API 키와 FFmpeg가 필요합니다.",
    )


def analyze_video(request: AnalyzeRequest) -> VideoAnalysis:
    settings = get_settings()
    if not settings.openai_api_key:
        return fallback_analysis(request, "OpenAI API 키가 없어 기본값으로 채웠습니다.")

    try:
        frame_paths = extract_preview_frames(request.video_ids, uuid.uuid4().hex)
    except Exception as error:
        return fallback_analysis(request, f"프레임 추출 실패: {error}")

    if not frame_paths:
        return fallback_analysis(request, "영상에서 분석용 프레임을 추출하지 못했습니다.")

    content = [
        {
            "type": "input_text",
            "text": (
                "너는 3040 주부 대상 '살림핏' 쇼츠 기획자다. "
                "첨부된 영상 프레임들을 보고 쇼츠 제작에 필요한 입력값을 JSON으로만 작성해라. "
                f"content_type은 다음 중 하나만 선택해라: {', '.join(CONTENT_TYPES)}. "
                "scene_description은 실제 보이는 장면 순서 중심으로 짧지만 구체적으로 써라. "
                "선정이 애매하면 가장 안전한 살림/생활 꿀팁 방향으로 잡아라.\n\n"
                "형식:\n"
                "{"
                '"topic":"주제",'
                '"content_type":"콘텐츠 유형",'
                '"scene_description":"장면 설명",'
                '"recommended_duration_seconds":30,'
                '"notes":"짧은 분석 메모"'
                "}"
            ),
        }
    ]

    for frame_path in frame_paths[:8]:
        data = base64.b64encode(frame_path.read_bytes()).decode("ascii")
        content.append({"type": "input_image", "image_url": f"data:image/jpeg;base64,{data}"})

    client = OpenAI(api_key=settings.openai_api_key)
    response = client.responses.create(
        model=settings.openai_model,
        input=[{"role": "user", "content": content}],
    )

    text = response.output_text.strip()
    if text.startswith("```"):
        text = text.strip("`").removeprefix("json").strip()

    try:
        analysis = VideoAnalysis(**json.loads(text))
    except Exception:
        return fallback_analysis(request, "AI 분석 결과를 JSON으로 읽지 못해 기본값으로 채웠습니다.")

    if analysis.content_type not in CONTENT_TYPES:
        analysis.content_type = "생활 꿀팁"
    return analysis
