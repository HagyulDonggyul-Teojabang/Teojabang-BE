import io
import json
import os
from pathlib import Path
from typing import Literal
from dotenv import load_dotenv
from fastapi import FastAPI, Form, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from google import genai
from google.genai import types
from PIL import Image
from pydantic import BaseModel

load_dotenv(Path(__file__).parent / ".env")
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

app = FastAPI()
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"]
)

BASE = Path(__file__).parent
HOUSES = json.loads((BASE / "houses.json").read_text(encoding="utf-8"))

MAX_HOUSES = 3
PHOTO_SLOTS = ["house1", "house2", "house3"]
for _slot in PHOTO_SLOTS:
    (BASE / _slot).mkdir(exist_ok=True)
    app.mount(f"/{_slot}", StaticFiles(directory=BASE / _slot), name=_slot)

def save_houses():
    (BASE / "houses.json").write_text(
        json.dumps(HOUSES, ensure_ascii=False, indent=2), encoding="utf-8"
    )

class DiagnosisItem(BaseModel):
    category: str
    status: Literal["good", "caution", "danger", "onsite"]
    note: str

FALLBACK_DIAGNOSIS = [
    {"category": "지붕", "status": "onsite", "note": "AI 분석 일시 불가 — 현장 확인 필요"},
    {"category": "외벽", "status": "onsite", "note": "AI 분석 일시 불가 — 현장 확인 필요"},
    {"category": "창호", "status": "onsite", "note": "AI 분석 일시 불가 — 현장 확인 필요"},
    {"category": "누수", "status": "onsite", "note": "AI 분석 일시 불가 — 현장 확인 필요"},
    {"category": "곰팡이", "status": "onsite", "note": "AI 분석 일시 불가 — 현장 확인 필요"},
    {"category": "노후도", "status": "onsite", "note": "AI 분석 일시 불가 — 현장 확인 필요"},
]

def format_ai_error(exc: Exception) -> str:
    msg = str(exc)
    if "429" in msg or "RESOURCE_EXHAUSTED" in msg or "quota" in msg.lower():
        return "Gemini API 일일/분당 호출 한도를 초과했습니다. 잠시 후 다시 시도하거나 API 키·요금제를 확인해 주세요."
    if not os.getenv("GEMINI_API_KEY"):
        return "GEMINI_API_KEY가 설정되지 않았습니다. Teojabang-BE/.env 파일을 확인해 주세요."
    return f"AI 사진 분석에 실패했습니다: {msg}"

PROMPT = """당신은 제주 농촌 빈집의 상태를 진단하는 도우미입니다.
이 빈집의 사진들을 종합해 아래 항목을 평가하세요.

평가 항목: 지붕, 외벽, 창호, 누수, 곰팡이, 노후도

각 항목의 status는 반드시 다음 중 하나:
- "good" (양호) / "caution" (주의) / "danger" (위험) / "onsite" (사진으로 판단 불가 → 현장 확인)

규칙:
- 사진에서 실제로 보이는 근거로만 판정. 추측 금지.
- 안 보이는 항목은 반드시 "onsite".
- note는 한국어로 짧은 이유 한 문장."""

def shrink_image(data: bytes) -> bytes:
    img = Image.open(io.BytesIO(data))
    img.thumbnail((1024, 1024))
    buf = io.BytesIO()
    img.convert("RGB").save(buf, format="JPEG", quality=80)
    return buf.getvalue()

def analyze_image_parts(image_parts):
    """사진 조각들을 AI로 분석해 진단 목록(JSON)을 반환"""
    response = client.models.generate_content(
        model="gemini-3.5-flash",
        contents=image_parts + [PROMPT],
        config={
            "response_mime_type": "application/json",
            "response_schema": list[DiagnosisItem],
            "temperature": 0,
        },
    )
    return json.loads(response.text)

def analyze_photos(photo_dir: str):
    """폴더 안 사진들을 분석"""
    folder = BASE / photo_dir
    image_parts = []
    for img_path in sorted(folder.glob("*")):
        if img_path.suffix.lower() in [".jpg", ".jpeg", ".png"]:
            data = shrink_image(img_path.read_bytes())
            image_parts.append(types.Part.from_bytes(data=data, mime_type="image/jpeg"))
    if not image_parts:
        raise FileNotFoundError(f"{photo_dir}에 분석할 사진이 없습니다")
    return analyze_image_parts(image_parts)

def analyze_photos_or_fallback(photo_dir: str) -> tuple[list, str | None]:
    """AI 분석 시도. 실패하면 fallback 진단과 경고 메시지 반환."""
    try:
        return analyze_photos(photo_dir), None
    except Exception as e:
        print(f"[AI] 분석 실패, fallback 사용: {e}")
        return [item.copy() for item in FALLBACK_DIAGNOSIS], format_ai_error(e)

# 서버 켤 때 각 집을 photoDir 사진으로 진단 (사진이 바뀌면 결과도 바뀜)
# 폴더가 없거나 비어있으면 실패하고 houses.json의 기존 값 유지 (서버는 계속 켜짐)
for house in HOUSES:
    try:
        print(f"[AI] {house['name']} 사진 분석 중...")
        house["diagnosis"] = analyze_photos(house["photoDir"])
        print("[AI] 분석 완료!")
    except Exception as e:
        print(f"[AI] 분석 실패, 기존 데이터 사용: {e}")

# 빈집 목록 주는 주소
@app.get("/houses")
def get_houses():
    return HOUSES

# 등록된 빈집·사진 전체 초기화
@app.delete("/houses")
def reset_houses():
    HOUSES.clear()
    for slot in PHOTO_SLOTS:
        for f in (BASE / slot).glob("*"):
            f.unlink()
    save_houses()
    return {"message": "초기화 완료"}

# ⭐ 사진 업로드 → AI 진단 (미리보기용, 등록은 아님)
@app.post("/analyze")
async def analyze(files: list[UploadFile] = File(...)):
    image_parts = []
    for f in files:
        data = shrink_image(await f.read())
        image_parts.append(types.Part.from_bytes(data=data, mime_type="image/jpeg"))
    try:
        diagnosis = analyze_image_parts(image_parts)
    except Exception as e:
        raise HTTPException(status_code=503, detail=format_ai_error(e)) from e
    return {"diagnosis": diagnosis}

# 빈집 등록 (최대 3채) — 사진 저장 + AI 진단 + houses.json 반영
@app.post("/houses")
async def register_house(
    name: str = Form(...),
    region: str = Form(...),
    address: str = Form(...),
    area: float = Form(...),
    rent: int = Form(...),
    deposit: int = Form(...),
    vehicleAccess: bool = Form(False),
    hasWarehouse: bool = Form(False),
    hasYard: bool = Form(False),
    otherFeatures: str = Form(""),
    publicTransportScore: int = Form(...),
    files: list[UploadFile] = File(...),
):
    if len(HOUSES) >= MAX_HOUSES:
        raise HTTPException(400, "빈집은 최대 3채까지 등록할 수 있습니다")

    slot = PHOTO_SLOTS[len(HOUSES)]
    folder = BASE / slot
    for old in folder.glob("*"):
        old.unlink()

    saved_names = []
    for i, f in enumerate(files):
        try:
            data = shrink_image(await f.read())
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"이미지 처리 실패 ({f.filename}): {e}") from e
        filename = f"img{i + 1}.jpg"
        (folder / filename).write_bytes(data)
        saved_names.append(filename)

    diagnosis, ai_warning = analyze_photos_or_fallback(slot)

    house = {
        "id": f"house-{len(HOUSES) + 1}",
        "name": name,
        "region": region,
        "address": address,
        "area": area,
        "rent": rent,
        "deposit": deposit,
        "imageUrl": f"http://localhost:8000/{slot}/{saved_names[0]}",
        "vehicleAccess": vehicleAccess,
        "hasWarehouse": hasWarehouse,
        "hasYard": hasYard,
        "publicTransportScore": publicTransportScore,
        "photoDir": slot,
        "diagnosis": diagnosis,
    }
    if otherFeatures.strip():
        house["otherFeatures"] = otherFeatures.strip()
    if ai_warning:
        house["aiWarning"] = ai_warning
    HOUSES.append(house)
    save_houses()
    return house