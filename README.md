# Salimfit AI Shorts MVP

살림핏 AI 쇼츠 에디터의 초반 로컬 MVP입니다.

이 MVP는 사용자가 직접 촬영한 영상을 업로드하고, 영상 주제/장면 설명을 입력하면 쇼츠용 대본, 자막, 제목, 해시태그를 생성한 뒤 최종 MP4를 만들 수 있게 구성되어 있습니다.

## 포함 기능

- 원본 영상 업로드
- 쇼츠 정보 입력
- OpenAI API 기반 대본/자막/제목/해시태그 생성
- ElevenLabs API 기반 TTS 생성
- API 키가 없을 때도 테스트 가능한 무음 TTS fallback
- FFmpeg 기반 영상 + 음성 + 자막 합성
- 완성본 다운로드

## 준비물

- Python 3.11 이상 권장
- FFmpeg 설치 및 PATH 등록
- OpenAI API 키
- ElevenLabs API 키

API 키가 없어도 앱 화면과 합성 흐름은 테스트할 수 있습니다. 이 경우 대본은 로컬 템플릿으로 생성되고, TTS는 무음 오디오로 대체됩니다.

## 실행 방법

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload
```

브라우저에서 아래 주소로 접속하세요.

```text
http://127.0.0.1:8000
```

## .env 설정

```env
OPENAI_API_KEY=
OPENAI_MODEL=gpt-5.4-mini
ELEVENLABS_API_KEY=
ELEVENLABS_VOICE_ID=
```

`ELEVENLABS_VOICE_ID`를 비워두면 기본값으로 설정된 voice id를 사용합니다.

## 작업 흐름

1. 원본 세로 영상을 업로드합니다.
2. 주제, 콘텐츠 유형, 장면 설명을 입력합니다.
3. 대본을 생성합니다.
4. 대본을 확인하고 필요하면 수정합니다.
5. TTS와 자막을 생성합니다.
6. 최종 영상을 합성합니다.
7. MP4를 다운로드합니다.

