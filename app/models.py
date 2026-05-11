from pydantic import BaseModel, Field


class ScriptRequest(BaseModel):
    topic: str = ""
    content_type: str = "청소 꿀팁"
    duration_seconds: int = Field(default=30, ge=10, le=90)
    scene_description: str = ""
    tone: str = "밝고 또렷한 3040 주부 쇼츠 톤"
    include_sales: bool = False


class ScriptResult(BaseModel):
    tts_script: str
    captions: list[str]
    timeline: list[str]
    titles: list[str]
    thumbnail_phrases: list[str]
    hashtags: list[str]
    pinned_comment: str


class AnalyzeRequest(BaseModel):
    video_ids: list[str] = Field(min_length=1)
    duration_seconds: int = Field(default=30, ge=10, le=90)


class VideoAnalysis(BaseModel):
    topic: str
    content_type: str
    scene_description: str
    recommended_duration_seconds: int = 30
    notes: str = ""


class RenderRequest(BaseModel):
    video_ids: list[str] = Field(min_length=1)
    tts_script: str
    captions: list[str]
    duration_seconds: int = Field(default=30, ge=10, le=90)
