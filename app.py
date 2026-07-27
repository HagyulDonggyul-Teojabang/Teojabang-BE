import os
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI, UploadFile, File
from fastapi.responses import HTMLResponse
from google import genai
from google.genai import types

# --- 준비: 키 읽고 Gemini 연결 ---
load_dotenv(Path(__file__).parent / ".env")
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
app = FastAPI()

PROMPT = """당신은 제주 농촌 빈집의 상태를 진단하는 도우미입니다.
아래는 한 빈집의 사진 여러 장입니다. 사진들을 종합해 아래 항목만 평가하세요.

평가 항목: 지붕, 외벽, 창호, 누수 흔적, 곰팡이, 전반 노후도

각 항목을 다음 중 하나로 판정하세요:
양호 / 주의 / 위험 / 판단불가 (사진에 안 보이면 반드시 '판단불가')

규칙:
- 사진에서 실제로 보이는 근거로만 판정. 추측 금지.
- 각 항목을 "항목: 판정 - 짧은 이유" 형식으로 한 줄씩 써주세요."""

# --- 홈 화면: 사진 올리는 폼 ---
@app.get("/", response_class=HTMLResponse)
def home():
    return """
    <html><body style="font-family: sans-serif; max-width: 600px; margin: 40px auto;">
      <h1>🏠 터잡앙 - 빈집 상태 진단</h1>
      <form action="/analyze" method="post" enctype="multipart/form-data">
        <p>빈집 사진을 올려주세요 (여러 장 가능)</p>
        <input type="file" name="files" multiple accept="image/*"><br><br>
        <button type="submit">분석하기</button>
      </form>
    </body></html>
    """

# --- 분석: 사진 받아서 AI 돌리기 ---
@app.post("/analyze", response_class=HTMLResponse)
async def analyze(files: list[UploadFile] = File(...)):
    image_parts = []
    for f in files:
        data = await f.read()
        mime = f.content_type or "image/jpeg"
        image_parts.append(types.Part.from_bytes(data=data, mime_type=mime))

    response = client.models.generate_content(
        model="gemini-3.5-flash",
        contents=image_parts + [PROMPT],
    )
    result = response.text.replace("\n", "<br>")
    return f"""
    <html><body style="font-family: sans-serif; max-width: 600px; margin: 40px auto;">
      <h1>진단 결과</h1>
      <p>{result}</p>
      <a href="/">← 다시 분석하기</a>
    </body></html>
    """