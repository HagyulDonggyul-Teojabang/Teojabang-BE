# 프론트엔드 수정 임시 보관

`Teojabang-FE` 레포에 아직 push 권한이 없어서, 완성된 수정 파일을 여기 임시로 올려둠.
**Teojabang-FE의 실제 위치**: `TEOJABANG-Project-FE/src/components/HousePhotoAnalyze.tsx`

## 변경 내용
`initialRows()`가 빈집 등록 칸을 1개만 먼저 보여주고 "+" 버튼을 눌러야 3개까지 늘어나던 것을,
처음부터 3칸(빈집 1/2/3) 다 보이도록 수정. 순위 비교에는 3채가 필요하기 때문.

## 반영 방법
Teojabang-FE 쓰기 권한이 생기면, 이 폴더 안 파일을 `TEOJABANG-Project-FE/src/components/HousePhotoAnalyze.tsx`에 덮어쓰고 이 폴더는 삭제.
