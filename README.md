# STAT2030 성적 조회

## 실행

```bash
cd /home/zhcy0519/prj/grading
uv sync
uv run streamlit run app.py
```

터미널에 출력되는 로컬 URL(기본값 `http://localhost:8501`)을 브라우저에서 여세요.

## SQLite 데이터 확인

프로젝트 폴더에서 SQLite 명령행을 열고 테이블을 조회할 수 있습니다.

```bash
cd /home/zhcy0519/prj/grading
sqlite3 stat2030.db
```

전체 학생 조회:

```sql
.headers on
.mode column
SELECT * FROM students;
```

등급별 인원수 조회:

```sql
SELECT grade, COUNT(*) AS count
FROM students
GROUP BY grade
ORDER BY CASE grade WHEN 'A' THEN 1 WHEN 'B' THEN 2 WHEN 'C' THEN 3 ELSE 4 END;
```

`sqlite3: command not found`가 나오면 Ubuntu/WSL에서 CLI만 설치하세요. Python의 표준 라이브러리 `sqlite3`는 별도 설치가 필요 없습니다.

```bash
sudo apt update
sudo apt install sqlite3
```

앱 최초 실행 시 `data/scr.csv`에서 점수를 계산하여 `stat2030.db`의 `students` 테이블을 생성합니다. DB/테이블이 이미 있으면 CSV를 다시 읽어 덮어쓰지 않습니다.

## 산정 기준

- 출석: 결석 0~1회 10점, 2~3회 8점, 4~5회 6점, 6회 이상 0점
- 총점: 중간 + 기말 + 출석 + 과제
- 순위: 총점 기준 공동 순위(competition ranking); 동점일 때 학점 정원 배정은 CSV 입력 순서 기준
- 학점: 출석 또는 과제 0점은 예외 F. 나머지는 A/B/C 누적 정원이 각각 30%/70%/95%를 넘지 않도록 하향 반올림하며, 예외 F로 생긴 자리는 다른 학점으로 넘기지 않습니다.
- 예외 F로 전체 F 비율이 5%를 넘을 수 있습니다.

## 파일 구성

- `app.py`: Streamlit 성적 조회 및 그래프
- `src/data_manager.py`: Pandas 계산, SQLite 생성/조회
- `tests/test_gradebook.py`: 산정 규칙 테스트
- `data/scr.csv`: 원본 성적 데이터
- `stat2030.db`: 최초 실행 시 생성되는 SQLite 파일
