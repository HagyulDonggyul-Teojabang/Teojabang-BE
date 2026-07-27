# AI 코딩 어시스턴트 지침 — 터잡앙 (Backend + Frontend)

> 이 파일은 **코딩 작업용** 컨텍스트다. 프로젝트 배경·문제 정의는 [상위 CLAUDE.md](../CLAUDE.md), 프론트엔드 상세는 [FE README](Teojabang-FE/TEOJABANG-Project-FE/README.md), **UI·디자인 상세**는 [DESIGN.md](Teojabang-FE/TEOJABANG-Project-FE/DESIGN.md)를 참고한다.
>
> 백엔드(`backend/`)와 프론트엔드(`Teojabang-FE/TEOJABANG-Project-FE/`, 별도 git 저장소)가 이 폴더 안에 함께 있고, 이 파일이 둘 다의 공통 지침이다.

---

## 1. 프로젝트 요약

| 항목       | 내용                                                                             |
| ---------- | -------------------------------------------------------------------------------- |
| **서비스** | 터잡앙 — AI 기반 청년농 맞춤 빈집 분석·비교 (MVP 데모)                          |
| **구성**   | React 프론트엔드(SPA) + Python/FastAPI 백엔드. 등록 빈집 3채 대상 4단계 사용자 플로우 |
| **현재 AI**| Google Gemini(`gemini-3.5-flash`) **연동 완료·실제 동작 중**. 백엔드가 사진을 분석해 진단 생성 |
| **mock**   | `mockHouses.ts`는 오프라인 데모 대체용으로만 유지. 실제 실행 시엔 백엔드 `/houses` API 데이터 사용 |

### 사용자 플로우

```
조건 입력 → AI 분석·적합도 순위 → 정착비용 → 현장 방문 신청
```

| 단계 | 컴포넌트               | 핵심 로직                         |
| ---- | ---------------------- | ---------------------------------- |
| 1    | `ConditionForm.tsx`    | `UserConditions` 입력              |
| 2    | `RankingResult.tsx`    | `rankHouses()` + `diagnosis` 표시  |
| 3    | `CostReport.tsx`       | `calculateCost()` + `estimateRepairCost()` |
| 4    | `VisitApplication.tsx` | 방문 신청 + `onsite` 체크리스트    |

별도로 상단 "관리자: 빈집 등록" 토글을 누르면 `HouseRegister.tsx` 화면에서 사진을 업로드해 **그 자리에서 실시간으로** Gemini 진단을 호출해볼 수 있다 (`/analyze`).

---

## 2. 기술 스택

### Backend (`backend/`)

| 구분        | 기술                                              |
| ----------- | -------------------------------------------------- |
| 언어        | Python 3.13                                        |
| 프레임워크  | FastAPI + Uvicorn(`--reload`)                       |
| AI          | Google Gemini(`google-genai`), 모델 `gemini-3.5-flash` (server.py에 하드코딩) |
| 이미지 처리 | Pillow — 업로드 사진을 1024px 이하로 축소 후 전송   |
| 데이터 검증 | Pydantic (`DiagnosisItem`, `response_schema`로 Gemini 응답 구조 강제) |
| 환경 변수   | python-dotenv (`.env`에서 `GEMINI_API_KEY` 로드)     |
| 저장소      | 없음 — `houses.json` 파일을 서버 시작 시 메모리로 읽음 |

### Frontend (`Teojabang-FE/TEOJABANG-Project-FE/`)

| 구분      | 기술                                |
| --------- | ------------------------------------ |
| 빌드      | Vite 8                               |
| UI        | React 19                             |
| 언어      | TypeScript 6                         |
| 스타일    | CSS (`index.css` + 컴포넌트 클래스)  |
| 상태      | `useState` / `useMemo` (로컬)        |
| 저장      | `localStorage` (방문 신청)           |

### 터미널 명령

```bash
# backend
cd backend
python -m venv venv && source venv/bin/activate
pip install fastapi uvicorn python-dotenv google-genai pillow pydantic
uvicorn server:app --reload      # http://localhost:8000, .env에 GEMINI_API_KEY 필요

# frontend (별도 터미널)
cd backend/Teojabang-FE/TEOJABANG-Project-FE
npm install
npm run dev      # 개발 서버 (기본 http://localhost:5173)
npm run build    # tsc + vite build
npm run preview  # 빌드 미리보기
npm run lint     # ESLint
```

---

## 3. 디렉터리 구조

```
backend/
├── server.py                # 메인 서버. GET /houses, POST /analyze. 신규 기능은 여기에 추가
├── app.py, app_fast.py       # 이전 프로토타입 (삭제 전 사용처 확인)
├── houses.json               # 빈집 3채 데이터 + 진단 결과 (서버 재시작 시 메모리에서만 갱신)
├── house1/                   # 실제 분석에 쓰이는 샘플 사진
└── Teojabang-FE/TEOJABANG-Project-FE/   # 프론트엔드 (별도 git 저장소)
    └── src/
        ├── App.tsx                 # 4단계 플로우·단계 네비게이션
        ├── types/index.ts          # House, UserConditions, DiagnosisItem 등
        ├── data/mockHouses.ts      # 오프라인 데모용 목업 (실사용 경로 아님)
        ├── utils/
        │   ├── scoring.ts          # 적합도 점수·순위·추천 이유
        │   ├── costCalculator.ts   # 초기 정착비용 + 예상 수리비 계산
        │   ├── visitStorage.ts     # 방문 신청 localStorage
        │   └── format.ts           # 금액·상태 라벨 포맷
        └── components/
            ├── ConditionForm.tsx
            ├── RankingResult.tsx
            ├── CostReport.tsx
            ├── VisitApplication.tsx
            └── HouseRegister.tsx    # 관리자용 실시간 AI 진단 데모
```

### 핵심 타입 (`types/index.ts`)

- `DiagnosisStatus`: `'good' | 'caution' | 'danger' | 'onsite'`
- `DiagnosisItem`: `{ category, status, note }`
- `House`: 빈집 기본정보 + `diagnosis[]`
- `UserConditions`: 지역·작목·농지·예산·차량·창고·마당
- `AppStep`: `'conditions' | 'ranking' | 'cost' | 'visit' | 'complete'`

---

## 4. 코딩 가이드라인

### Backend (Python/FastAPI)

- 신규 엔드포인트는 `server.py`에 추가. `app.py`/`app_fast.py`는 이전 프로토타입이라 삭제 전 사용처 확인.
- `DiagnosisItem` 구조(`category`/`status`/`note`, status는 `good|caution|danger|onsite`)는 프론트 타입과 반드시 일치시킬 것.
- `houses.json`은 서버가 메모리로 읽어 쓰는 파일 — 구조를 바꾸면 프론트 `House` 타입도 같이 확인.

### 언어 및 타입 (Frontend)

- TypeScript strict 준수. `any` 사용 지양.
- 공통 타입은 `src/types/index.ts`에 정의하고 `import type` 사용.
- enum 대신 union type/string literal 유지 (기존 패턴 따름).

### React

- 함수형 컴포넌트 + named export / default export 혼용은 기존 파일 패턴 유지.
- props는 interface로 명시 (`ConditionForm`, `RankingResult` 등 참고).
- 전역 상태 라이브러리(Redux, Zustand 등) 추가하지 않음. `App.tsx` 로컬 상태로 충분.
- 파생 데이터는 `useMemo`로 계산 (`ranked`, `cost` 패턴).

### 스타일링

- Tailwind·CSS-in-JS 도입하지 않음.
- `index.css`의 기존 클래스(`app`, `step-nav`, 카드·버튼 등) 재사용.
- UI 톤: 제주 농촌·청년농 서비스 — 깔끔하고 읽기 쉬운 데모 UI.
- **색상·타이포·레이아웃·컴포넌트별 디자인 스펙**은 [DESIGN.md](Teojabang-FE/TEOJABANG-Project-FE/DESIGN.md) 참고. UI 작업 시 해당 문서를 우선 참고하고, 이 파일과 충돌하면 DESIGN.md를 따른다.

### 파일·로직 분리

- **UI** → `components/`
- **순수 계산** → `utils/` (점수, 비용, 포맷)
- **정적 데이터** → `data/`
- **플로우 조율** → `App.tsx`만

### 범위 및 변경 원칙

- MVP 범위: 빈집 **3채**, 4단계 플로우, Gemini 진단 (mock은 오프라인 대체용).
- 요청 없이 새 인프라(DB, 클라우드 스토리지, 인증, 새 백엔드 프레임워크 등) 추가하지 않음 — 지금 FastAPI + `houses.json` 구조가 MVP 범위.
- 불필요한 추상화·과도한 리팩터링 지양. 최소 diff로 목표 달성.
- 이 파일·README 수정은 사용자 요청 시에만.

### 주석

- 점수 산출·비용 계산 등 **비즈니스 로직**에만 간단히.
- 자명한 JSX·타입에는 주석 생략.

---

## 5. Gemini 연동 — 실제 동작 방식

이미 연동되어 실제로 동작 중이다 (예정이 아님).

### 환경 변수

`backend/.env`에 설정, Git 추적 금지(`.gitignore`에 포함됨).

```env
GEMINI_API_KEY=...
```

모델명(`gemini-3.5-flash`)은 현재 `server.py`에 하드코딩되어 있고 env로 분리되어 있지 않음.

### 보안 (충족됨)

- API 키는 **백엔드 `.env`에만 존재**하고 프론트엔드 코드/번들에는 전혀 노출되지 않는다.
- 프론트는 백엔드 HTTP API(`/houses`, `/analyze`)만 호출하며, Gemini를 직접 부르지 않는다.

### 실제 데이터 흐름

```
[서버 시작] 각 집의 photoDir 사진을 자동 분석 (사진 없으면 기존 값 유지)
    또는
[관리자 화면] 사진 여러 장 업로드 → POST /analyze
    ↓
[FastAPI server.py] Gemini(gemini-3.5-flash) 호출
    (프롬프트: 지붕·외벽·창호·누수·곰팡이·노후도 → 양호·주의·위험·현장확인)
    ↓
[응답] DiagnosisItem[] JSON (Pydantic response_schema로 구조 강제)
    ↓
[프론트] House.diagnosis에 반영 → rankHouses() → RankingResult → CostReport → VisitApplication
```

### 프롬프트·응답 규칙

- 실제 분석 항목은 **지붕, 외벽, 창호, 누수, 곰팡이, 노후도** 6개로 한정 (`houses.json`에 손으로 써둔 예시 데이터는 11개 항목이라 더 상세하지만, 실제 Gemini 응답은 6개 항목만 옴).
- 상태값은 반드시 `good | caution | danger | onsite` 중 하나.
- 사진만으로 판단 불가한 항목은 `onsite` + note 안내.
- `House.diagnosis` 구조를 유지해야 `scoring.ts`, `VisitApplication` 체크리스트를 그대로 재사용할 수 있다.

### mock과의 관계

- `mockHouses.ts`는 백엔드 없이 오프라인으로 프론트만 켜서 데모할 때 대체용으로 유지.
- 실제 실행 시 `App.tsx`는 항상 `/houses` API를 호출해 데이터를 가져온다.

---

## 6. AI 어시스턴트 작업 시 체크리스트

작업 전:

1. 4단계 플로우가 깨지지 않는지 확인.
2. `types/index.ts`와 기존 utils 시그니처 호환 유지.
3. 백엔드 변경 시 프론트 타입(`DiagnosisItem` 등)과의 호환 여부 확인.
4. MVP 3채·데모 시연 가능 상태 유지.

작업 후:

1. 백엔드 변경 시 `uvicorn --reload`로 재시작되는지, `curl localhost:8000/houses`가 정상 응답하는지 확인.
2. 프론트 변경 시 `npm run build` / `npm run lint` 통과 확인.
3. API 키·비밀값이 코드/커밋에 포함되지 않았는지 확인.
4. git commit은 **사용자가 요청할 때만** 수행.

---

## 7. 참고 문서

- [상위 CLAUDE.md](../CLAUDE.md) — 프로젝트 전체 개요
- [FE 배경 README](Teojabang-FE/README.md) — 문제 정의, MVP 기능, 시장성
- [FE README](Teojabang-FE/TEOJABANG-Project-FE/README.md) — 구현 현황, 실행 방법
- [DESIGN.md](Teojabang-FE/TEOJABANG-Project-FE/DESIGN.md) — UI·디자인 가이드 (색상, 타이포, 레이아웃, 컴포넌트 스펙)