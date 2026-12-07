import pandas as pd
import streamlit as st

from src.data_manager import (
    DB_COLUMNS,
    exception_failures,
    fetch_students,
    find_students,
    grade_distribution,
)

st.set_page_config(page_title="STAT2030 성적 조회", page_icon="📊", layout="wide")

MESSAGES = {
    "A": "훌륭한 성과예요! 꾸준한 노력이 빛났습니다. 다음 목표도 응원할게요!",
    "B": "좋은 결과입니다. 지금의 페이스를 유지하면 더 성장할 수 있어요!",
    "C": "수고 많았어요. 조금씩 보완해 나가면 분명 더 좋은 결과가 기다릴 거예요!",
    "F": "이번 결과가 전부는 아니에요. 충분히 다시 해낼 수 있습니다. 다음 도전을 응원할게요!",
}

if "show_result" not in st.session_state:
    st.session_state.show_result = False
if "lookup_sid" not in st.session_state:
    st.session_state.lookup_sid = ""
if "lookup_name" not in st.session_state:
    st.session_state.lookup_name = ""


def reset_lookup() -> None:
    st.session_state.show_result = False
    st.session_state.lookup_sid = ""
    st.session_state.lookup_name = ""


st.title("STAT2030 성적 조회")
st.caption(
    "동점자는 입력된 순서로 학점을 배정하며, 순위는 동점자 공동 순위(competition ranking)입니다. "
    "A/B/C 정원은 각각 누적 30%/70%/95% 이내로 내림 처리합니다. "
    "출석 0점 또는 과제 0점인 예외 F가 있으면 F 비율은 5%를 초과할 수 있습니다."
)

try:
    students = fetch_students()
except (FileNotFoundError, ValueError, pd.errors.ParserError) as error:
    st.error(f"데이터를 불러오지 못했습니다: {error}")
    st.stop()

if st.session_state.show_result:
    matches = find_students(st.session_state.lookup_sid, st.session_state.lookup_name)
    if matches.empty:
        st.warning("입력하신 학번 또는 이름에 해당하는 학생을 찾을 수 없습니다.")
    elif not st.session_state.lookup_sid.strip() and len(matches) > 1:
        st.warning("동명이인이 있습니다. 정확한 조회를 위해 학번도 입력해 주세요.")
    else:
        labels = {
            "sid": "학번", "name": "이름", "mid": "중간", "fin": "기말",
            "att": "출석", "hw": "과제", "total": "총점", "rank": "순위",
            "grade": "등급",
        }
        display = matches[list(labels)].rename(columns=labels)
        st.subheader(f"{matches.iloc[0]['name']} 학생 성적")
        st.dataframe(display, hide_index=True, use_container_width=True)
        for _, student in matches.iterrows():
            st.success(f"{student['name']} 학생: {MESSAGES[student['grade']]}")
    st.button("조회 완료", on_click=reset_lookup, use_container_width=True)
else:
    left, right = st.columns(2)
    with left:
        st.subheader("등급별 인원")
        distribution = grade_distribution(students)
        st.bar_chart(distribution.set_index("grade")["count"], stack=False)
        distribution["비율(%)"] = distribution["percentage"].map(lambda value: f"{value:.1f}%")
        st.dataframe(
            distribution[["grade", "count", "비율(%)"]].rename(
                columns={"grade": "등급", "count": "인원수"}
            ),
            hide_index=True,
            use_container_width=True,
        )
    with right:
        st.subheader("총점 분포")
        histogram = pd.cut(students["total"], bins=10).value_counts().sort_index()
        histogram.index = histogram.index.astype(str)
        st.bar_chart(histogram)

    st.subheader("학생 성적 조회")
    with st.form("lookup_form"):
        st.text_input("학번 (선택)", key="lookup_sid")
        st.text_input("이름 (선택)", key="lookup_name")
        submitted = st.form_submit_button("조회")
    if submitted:
        if not st.session_state.lookup_sid.strip() and not st.session_state.lookup_name.strip():
            st.warning("학번 또는 이름 중 하나 이상 입력해 주세요.")
        else:
            st.session_state.show_result = True
            st.rerun()

with st.expander("등급 산정 참고: 예외 F 학생"):
    failures = exception_failures(students)
    st.dataframe(failures[["sid", "name", "att", "hw", "total", "rank", "grade"]], hide_index=True, use_container_width=True)
