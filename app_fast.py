import os
import io
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI, UploadFile, File
from fastapi.responses import HTMLResponse
from google import genai
from google.genai import types
from PIL import Image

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

def shrink_image(data: bytes) -> bytes:
    """사진을 작게 줄여서 분석 속도를 높임"""
    img = Image.open(io.BytesIO(data))
    img.thumbnail((1024, 1024))   # 긴 쪽을 1024px로 축소
    buf = io.BytesIO()
    img.convert("RGB").save(buf, format="JPEG", quality=80)
    return buf.getvalue()

@app.get("/", response_class=HTMLResponse)
def home():
    return """
    <html><body style="font-family: sans-serif; max-width: 600px; margin: 40px auto;">
      <h1>🏠 터잡앙 - 빈집 상태 진단</h1>
      <form action="/analyze" method="post" enctype="multipart/form-data"
            onsubmit="document.getElementById('loading').style.display='block'">
        <p>빈집 사진을 올려주세요 (여러 장은 Cmd/Ctrl 누르고 선택)</p>
        <input type="file" name="files" multiple accept="image/*"><br><br>
        <button type="submit">분석하기</button>
      </form>
      <p id="loading" style="display:none; margin-top:20px;">⏳ 분석 중... 잠시만요</p>
    </body></html>
    """

@app.post("/analyze", response_class=HTMLResponse)
async def analyze(files: list[UploadFile] = File(...)):
    image_parts = []
    for f in files:
        data = await f.read()
        data = shrink_image(data)   # 사진 줄이기
        image_parts.append(types.Part.from_bytes(data=data, mime_type="image/jpeg"))

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",   # 더 빠른 모델
        contents=image_parts + [PROMPT],
    )
    result = response.text.replace("\n", "<br>")
    return f"""
    <html><body style="font-family: sans-serif; max-width: 600px; margin: 40px auto;">
      <h1>진단 결과</h1>
      <p><b>분석한 사진: {len(files)}장</b></p>
      <p>{result}</p>
      <a href="/">← 다시 분석하기</a>
    </body></html>
    """