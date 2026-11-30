import streamlit as st
import requests
import pandas as pd
from datetime import datetime, timedelta, timezone
from urllib.parse import unquote

# 페이지 기본 설정
st.set_page_config(
    page_title="기상청 단기예보 날씨 앱",
    page_icon="🌤️",
    layout="wide"
)

# 한국 표준시(KST) 설정
KST = timezone(timedelta(hours=9))

# 지역별 기상청 격자 좌표 (nx, ny) - 서울 중랑구 기본 포함 및 주요 지역 확장 가능
LOCATIONS = {
    "서울 중랑구": {"nx": 62, "ny": 128},
    "서울 강남구": {"nx": 61, "ny": 126},
    "서울 종로구": {"nx": 60, "ny": 127},
    "서울 마포구": {"nx": 59, "ny": 127},
    "서울 송파구": {"nx": 62, "ny": 126},
    "인천 연수구": {"nx": 55, "ny": 123},
    "경기 수원시": {"nx": 60, "ny": 121},
    "부산 해운대구": {"nx": 99, "ny": 75},
    "제주 제주시": {"nx": 53, "ny": 38},
}


def get_base_datetime(now_kst: datetime):
    """
    기상청 단기예보 발표 시각(02, 05, 08, 11, 14, 17, 20, 23시)에 맞춰
    가장 최근의 유효한 base_date와 base_time을 계산합니다.
    (API 데이터 제공 안정성을 위해 발표 시각 + 15분 이후부터 해당 회차 조회)
    """
    base_hours = [2, 5, 8, 11, 14, 17, 20, 23]
    current_minutes = now_kst.hour * 60 + now_kst.minute

    selected_hour = None
    target_date = now_kst.date()

    for h in reversed(base_hours):
        if current_minutes >= (h * 60 + 15):
            selected_hour = h
            break

    if selected_hour is None:
        selected_hour = 23
        target_date = target_date - timedelta(days=1)

    return target_date.strftime("%Y%m%d"), f"{selected_hour:02d}00"


def format_sky_and_pty(sky_code: str, pty_code: str) -> str:
    """하늘상태(SKY)와 강수형태(PTY) 코드를 직관적인 텍스트+이모지로 변환"""
    pty_map = {
        "1": "🌧️ 비",
        "2": "🌨️ 비/눈",
        "3": "❄️ 눈",
        "4": "🌦️ 소나기",
    }
    if pty_code in pty_map:
        return pty_map[pty_code]

    sky_map = {
        "1": "☀️ 맑음",
        "3": "⛅ 구름많음",
        "4": "☁️ 흐림",
    }
    return sky_map.get(sky_code, "정보없음")


@st.cache_data(ttl=600)
def fetch_kma_forecast(nx: int, ny: int, raw_api_key: str):
    """기상청 단기예보 API 호출 (인코딩/디코딩 키 자동 대응)"""
    now_kst = datetime.now(KST)
    base_date, base_time = get_base_datetime(now_kst)

    # 사용자가 인코딩 키를 넣었든 디코딩 키를 넣었든 안전하게 디코딩 후 requests params로 전달
    service_key = unquote(raw_api_key.strip())

    url = "http://apis.data.go.kr/1360000/VilageFcstInfoService_2.0/getVilageFcst"
    params = {
        "serviceKey": service_key,
        "pageNo": "1",
        "numOfRows": "1000",
        "dataType": "JSON",
        "base_date": base_date,
        "base_time": base_time,
        "nx": nx,
        "ny": ny,
    }

    response = requests.get(url, params=params, timeout=15)
    response.raise_for_status()
    data = response.json()

    header = data.get("response", {}).get("header", {})
    if header.get("resultCode") != "00":
        raise ValueError(f"기상청 API 오류 ({header.get('resultCode')}): {header.get('resultMsg')}")

    items = data["response"]["body"]["items"]["item"]
    return items, base_date, base_time


def parse_forecast_data(items: list):
    """API 응답 데이터를 날짜·시간별로 정리"""
    records = {}
    for item in items:
        fcst_date = item["fcstDate"]
        fcst_time = item["fcstTime"]
        category = item["category"]
        value = item["fcstValue"]

        key = (fcst_date, fcst_time)
        if key not in records:
            records[key] = {"date": fcst_date, "time": fcst_time}
        records[key][category] = value

    df = pd.DataFrame(list(records.values()))
    if not df.empty:
        df = df.sort_values(["date", "time"]).reset_index(drop=True)
    return df


# --- UI 구성 ---
st.title("🌤️ 우리 동네 날씨 예보")

# 스트림릿 Secrets에서 kma_api 로드
if "kma_api" not in st.secrets:
    st.error("Streamlit Secrets에 `kma_api`가 설정되어 있지 않습니다. Settings > Secrets에서 확인해 주세요.")
    st.stop()

api_key = st.secrets["kma_api"]

# 지역 선택 (기본값: 서울 중랑구)
selected_region = st.selectbox(
    "지역을 선택하세요",
    options=list(LOCATIONS.keys()),
    index=0
)

coords = LOCATIONS[selected_region]

try:
    with st.spinner(f"{selected_region} 날씨 정보를 불러오는 중입니다..."):
        items, base_date, base_time = fetch_kma_forecast(coords["nx"], coords["ny"], api_key)
        df = parse_forecast_data(items)

    now_kst = datetime.now(KST)
    today_str = now_kst.strftime("%Y%m%d")
    current_hour_str = f"{now_kst.hour:02d}00"

    # 1. 오늘 현재(가장 가까운 예보 시각) 기온 크게 표시
    today_df = df[df["date"] == today_str]
    if not today_df.empty:
        # 현재 시각 이후 가장 가까운 예보, 없으면 오늘 마지막 예보
        upcoming = today_df[today_df["time"] >= current_hour_str]
        current_row = upcoming.iloc[0] if not upcoming.empty else today_df.iloc[-1]
    else:
        current_row = df.iloc[0]

    curr_temp = current_row.get("TMP", "-")
    curr_sky = format_sky_and_pty(current_row.get("SKY", ""), current_row.get("PTY", "0"))
    curr_pop = current_row.get("POP", "-")
    curr_reh = current_row.get("REH", "-")

    st.markdown("---")
    st.subheader(f"📍 {selected_region} · 오늘 ({now_kst.strftime('%Y년 %m월 %d일')})")

    col_main, col_sub1, col_sub2, col_sub3 = st.columns([2, 1, 1, 1])
    with col_main:
        st.markdown(
            f"""
            <div style="padding: 16px 20px; border-radius: 12px; background-color: rgba(128, 128, 128, 0.08);">
                <div style="font-size: 16px; color: gray;">현재 기준 기온 ({current_row['time'][:2]}:00 예보)</div>
                <div style="font-size: 56px; font-weight: 800; line-height: 1.2;">{curr_temp}°C</div>
            </div>
            """,
            unsafe_allow_html=True
        )
    with col_sub1:
        st.metric("하늘상태", curr_sky)
    with col_sub2:
        st.metric("강수확률", f"{curr_pop}%")
    with col_sub3:
        st.metric("습도", f"{curr_reh}%")

    st.caption(f"기상청 발표 기준: {base_date[:4]}-{base_date[4:6]}-{base_date[6:]} {base_time[:2]}:00")

    # 2. 지금부터 3일간 예보 (아침 06시 / 정오 12시 / 저녁 18시)
    st.markdown("---")
    st.subheader("📅 3일간 시간대별 예보 (아침 · 정오 · 저녁)")

    target_slots = [
        ("🌅 아침 (06:00)", "0600"),
        ("☀️ 정오 (12:00)", "1200"),
        ("🌇 저녁 (18:00)", "1800"),
    ]

    weekday_names = ["월", "화", "수", "목", "금", "토", "일"]
    day_cols = st.columns(3)

    for idx in range(3):
        target_dt = now_kst.date() + timedelta(days=idx)
        target_date_str = target_dt.strftime("%Y%m%d")
        day_label = "오늘" if idx == 0 else ("내일" if idx == 1 else "모레")
        weekday_str = weekday_names[target_dt.weekday()]

        with day_cols[idx]:
            st.markdown(f"#### {day_label} · {target_dt.strftime('%m/%d')} ({weekday_str})")

            for slot_label, slot_time in target_slots:
                match = df[(df["date"] == target_date_str) & (df["time"] == slot_time)]
                with st.container(border=True):
                    st.markdown(f"**{slot_label}**")
                    if not match.empty:
                        row = match.iloc[0]
                        tmp = row.get("TMP", "-")
                        sky = format_sky_and_pty(row.get("SKY", ""), row.get("PTY", "0"))
                        pop = row.get("POP", "-")
                        reh = row.get("REH", "-")

                        st.markdown(f"### {tmp}°C · {sky}")
                        st.write(f"☔ 강수확률 **{pop}%**  |  💧 습도 **{reh}%**")
                    else:
                        st.caption("이미 지난 시각이거나 예보 데이터가 없습니다.")

except Exception as e:
    st.error(f"날씨 데이터를 가져오는 중 문제가 발생했습니다.\n\n상세 내용: {e}")
    st.info("공공데이터포털에서 '기상청_단기예보 ((구)_동네예보) 조회서비스' 활용신청 승인 여부와 Secrets의 `kma_api` 값을 확인해 주세요.")
