import os
from pathlib import Path
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv(Path(__file__).parent / ".env")
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

# 1. house1 폴더 안의 모든 사진 읽기
photo_dir = Path(__file__).parent / "house1"
image_parts = []
for img_path in sorted(photo_dir.glob("*")):
    if img_path.suffix.lower() in [".jpg", ".jpeg", ".png"]:
        data = img_path.read_bytes()
        mime = "image/png" if img_path.suffix.lower() == ".png" else "image/jpeg"
        image_parts.append(types.Part.from_bytes(data=data, mime_type=mime))

print(f"사진 {len(image_parts)}장 분석 시작...\n")

# 2. AI에게 줄 지시문
prompt = """당신은 제주 농촌 빈집의 상태를 진단하는 도우미입니다.
아래는 한 빈집의 사진 여러 장입니다. 사진들을 종합해 아래 항목만 평가하세요.

평가 항목: 지붕, 외벽, 창호, 누수 흔적, 곰팡이, 전반 노후도

각 항목을 다음 중 하나로 판정하세요:
양호 / 주의 / 위험 / 판단불가 (사진에 안 보이면 반드시 '판단불가')

규칙:
- 사진에서 실제로 보이는 근거로만 판정하세요. 추측 금지.
- 각 항목을 "항목: 판정 - 짧은 이유" 형식으로 한 줄씩 써주세요."""

# 3. 사진들 + 지시문을 함께 보내기
response = client.models.generate_content(
    model="gemini-3.5-flash",
    contents=image_parts + [prompt],
)
print(response.text)