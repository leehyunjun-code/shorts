let videoIds = [];
let latestScript = null;

const form = document.querySelector("#mvp-form");
const statusEl = document.querySelector("#status");
const renderButton = document.querySelector("#render");
const analyzeButton = document.querySelector("#analyze");

function setStatus(message) {
  statusEl.textContent = message;
}

function listItems(target, items) {
  target.innerHTML = "";
  for (const item of items || []) {
    const li = document.createElement("li");
    li.textContent = item;
    target.appendChild(li);
  }
}

async function uploadSelectedVideos() {
  if (videoIds.length) return true;

  const files = Array.from(document.querySelector("#video").files);
  if (!files.length) {
    setStatus("영상 필요");
    return false;
  }

  setStatus("업로드 중");
  const uploadData = new FormData();
  for (const file of files) {
    uploadData.append("files", file);
  }

  const uploadResponse = await fetch("/api/upload-many", {
    method: "POST",
    body: uploadData,
  });

  if (!uploadResponse.ok) {
    setStatus("업로드 실패");
    alert(await uploadResponse.text());
    return false;
  }

  const upload = await uploadResponse.json();
  videoIds = upload.video_ids || [];
  return videoIds.length > 0;
}

analyzeButton.addEventListener("click", async () => {
  analyzeButton.disabled = true;

  const uploaded = await uploadSelectedVideos();
  if (!uploaded) {
    analyzeButton.disabled = false;
    return;
  }

  setStatus("영상 분석");
  const response = await fetch("/api/analyze-video", {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      video_ids: videoIds,
      duration_seconds: Number(document.querySelector("#duration").value || 30),
    }),
  });

  if (!response.ok) {
    setStatus("분석 실패");
    analyzeButton.disabled = false;
    alert(await response.text());
    return;
  }

  const analysis = await response.json();
  document.querySelector("#topic").value = analysis.topic || "";
  document.querySelector("#contentType").value = analysis.content_type || "생활 꿀팁";
  document.querySelector("#scene").value = analysis.scene_description || "";
  if (analysis.recommended_duration_seconds) {
    document.querySelector("#duration").value = analysis.recommended_duration_seconds;
  }
  setStatus("분석 완료");
  analyzeButton.disabled = false;
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();

  const uploaded = await uploadSelectedVideos();
  if (!uploaded) return;

  const topicInput = document.querySelector("#topic");
  const sceneInput = document.querySelector("#scene");
  if (!topicInput.value.trim()) topicInput.value = "살림 꿀팁";
  if (!sceneInput.value.trim()) sceneInput.value = "업로드한 영상의 장면 순서에 맞춰 쇼츠를 구성합니다.";

  setStatus("대본 생성");
  const payload = {
    topic: topicInput.value,
    content_type: document.querySelector("#contentType").value,
    duration_seconds: Number(document.querySelector("#duration").value || 30),
    scene_description: sceneInput.value,
    include_sales: document.querySelector("#includeSales").checked,
  };

  const scriptResponse = await fetch("/api/script", {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(payload),
  });

  if (!scriptResponse.ok) {
    setStatus("대본 실패");
    alert(await scriptResponse.text());
    return;
  }

  latestScript = await scriptResponse.json();
  document.querySelector("#ttsScript").value = latestScript.tts_script || "";
  document.querySelector("#captions").value = (latestScript.captions || []).join("\n");
  listItems(document.querySelector("#titles"), latestScript.titles);
  listItems(document.querySelector("#thumbs"), latestScript.thumbnail_phrases);
  document.querySelector("#hashtags").textContent = (latestScript.hashtags || []).join(" ");
  renderButton.disabled = false;
  setStatus("대본 완료");
});

renderButton.addEventListener("click", async () => {
  if (!videoIds.length) return;
  setStatus("영상 생성");
  renderButton.disabled = true;

  const payload = {
    video_ids: videoIds,
    tts_script: document.querySelector("#ttsScript").value,
    captions: document
      .querySelector("#captions")
      .value.split("\n")
      .map((line) => line.trim())
      .filter(Boolean),
    duration_seconds: Number(document.querySelector("#duration").value || 30),
  };

  const response = await fetch("/api/render", {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    setStatus("생성 실패");
    renderButton.disabled = false;
    alert(await response.text());
    return;
  }

  const result = await response.json();
  document.querySelector("#download").innerHTML = `
    <a href="${result.download_url}">완성 영상</a><br />
    <a href="${result.subtitle_url}">자막 파일</a>
  `;
  setStatus("완료");
  renderButton.disabled = false;
});
