# Teojabang-BE

빈집을 살펴보고, 제주에 터잡앙, AI 기반 청년농 맞춤 빈집 분석·비교 서비스 (백엔드 레포지토리)

## 실행 방법

```bash
python -m venv venv && source venv/bin/activate
pip install fastapi uvicorn python-dotenv google-genai pillow pydantic
```

루트에 `.env` 파일을 만들고 Gemini API 키를 넣는다 ([Google AI Studio](https://aistudio.google.com/apikey)에서 개인 키 발급 가능):

```env
GEMINI_API_KEY=발급받은_키
```

서버 실행:

```bash
uvicorn server:app --reload
```

`http://localhost:8000/houses`가 `[]`를 반환하면 정상 실행된 것이다.

## API 명세

엔드포인트 목록·요청/응답 형식은 [API.md](API.md) 참고. 대화형 문서는 서버 실행 후 `http://localhost:8000/docs`에서도 볼 수 있다.

## 코딩 규칙

작업 방식·기술 스택·구조는 [CLAUDE.md](CLAUDE.md) 참고.
