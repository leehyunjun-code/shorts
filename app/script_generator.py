import json

from openai import OpenAI

from app.config import get_settings
from app.models import ScriptRequest, ScriptResult


def fallback_script(request: ScriptRequest) -> ScriptResult:
    topic = request.topic.strip()
    return ScriptResult(
        tts_script=(
            f"{topic}, 그냥 지나치면 계속 신경 쓰이죠. "
            f"오늘은 집에서 바로 따라 할 수 있는 방법으로 깔끔하게 정리해볼게요. "
            f"먼저 문제 장면을 확인하고, 준비물을 간단히 챙긴 뒤 순서대로 닦아주세요. "
            f"마지막 결과를 보면 차이가 확실합니다. 저장해두고 필요할 때 바로 따라 해보세요."
        ),
        captions=[
            f"{topic} 고민 끝",
            "그냥 두면 더 지저분해져요",
            "준비물은 간단하게",
            "순서대로 닦아주세요",
            "결과 차이 보이죠?",
            "저장하고 따라 해보세요",
        ],
        timeline=[
            "0~3초: 문제 장면과 강한 후킹",
            "4~8초: 공감 멘트",
            "9~14초: 준비물과 방법 소개",
            "15~24초: 실제 과정",
            "25~30초: 결과와 저장 유도",
        ],
        titles=[
            f"{topic} 이렇게 해보세요",
            f"{topic} 쉽게 끝내는 법",
            f"살림 고수들이 하는 {topic}",
            f"몰랐던 {topic} 꿀팁",
            f"{topic}, 이 방법이면 충분해요",
        ],
        thumbnail_phrases=["새것 됨", "이거 보세요", "깔끔 해결", "살림꿀팁", "저장 필수"],
        hashtags=["#살림핏", "#살림꿀팁", "#청소꿀팁", "#주부생활", "#생활꿀팁", "#집안일", "#쇼츠"],
        pinned_comment="필요할 때 보려고 저장해두세요. 다음엔 어떤 살림 꿀팁이 궁금하세요?",
    )


def generate_script(request: ScriptRequest) -> ScriptResult:
    settings = get_settings()
    if not settings.openai_api_key:
        return fallback_script(request)

    client = OpenAI(api_key=settings.openai_api_key)
    prompt = f"""
너는 '살림핏'이라는 3040 주부 대상 쇼츠 채널의 작가다.
아래 정보를 바탕으로 30초 내외 쇼츠 패키지를 JSON으로만 작성해라.

조건:
- 말투는 밝고 또렷하고 실용적이어야 한다.
- 남의 영상을 베끼지 말고 사용자가 제공한 장면에 맞춰 새로 쓴다.
- TTS 대본은 자연스러운 한국어 구어체로 쓴다.
- 자막은 모바일에서 읽기 쉽게 짧게 쓴다.
- 판매 요소가 false면 과한 구매 유도는 하지 않는다.

입력:
- 주제: {request.topic}
- 콘텐츠 유형: {request.content_type}
- 길이: {request.duration_seconds}초
- 장면 설명: {request.scene_description}
- 톤: {request.tone}
- 판매 요소: {request.include_sales}

반드시 아래 JSON 형식만 출력:
{{
  "tts_script": "문자열",
  "captions": ["짧은 자막"],
  "timeline": ["장면별 타임라인"],
  "titles": ["제목 5개"],
  "thumbnail_phrases": ["썸네일 문구 5개"],
  "hashtags": ["해시태그 10개"],
  "pinned_comment": "고정댓글"
}}
"""
    response = client.responses.create(
        model=settings.openai_model,
        input=prompt,
    )
    text = response.output_text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        text = text.removeprefix("json").strip()

    try:
        payload = json.loads(text)
        return ScriptResult(**payload)
    except Exception:
        return fallback_script(request)

