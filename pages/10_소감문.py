import streamlit as st
from google import genai
from google.genai import types

# 1. 페이지 기본 설정
st.set_page_config(
    page_title="AI 교육 소감문 작성기",
    page_icon="✍️",
    layout="centered"
)

# 2. 블루 계열 커스텀 CSS 적용
st.markdown("""
<style>
    /* 전체 배경 및 기본 폰트 스타일 */
    .stApp {
        background-color: #F4F8FD;
    }
    
    /* 메인 타이틀 스타일 */
    .main-title {
        color: #1E3A8A;
        font-size: 2.1rem;
        font-weight: 800;
        text-align: center;
        margin-bottom: 0.3rem;
    }
    .sub-title {
        color: #475569;
        font-size: 1rem;
        text-align: center;
        margin-bottom: 2rem;
    }

    /* 섹션 카드 컨테이너 스타일 */
    .section-header {
        color: #1D4ED8;
        font-size: 1.15rem;
        font-weight: 700;
        border-left: 4px solid #2563EB;
        padding-left: 10px;
        margin-top: 1.5rem;
        margin-bottom: 0.8rem;
    }
    .category-label {
        color: #1E40AF;
        font-size: 0.95rem;
        font-weight: 600;
        background-color: #DBEAFE;
        padding: 4px 10px;
        border-radius: 6px;
        display: inline-block;
        margin-bottom: 0.5rem;
    }

    /* 기본 버튼 블루 테마 */
    div.stButton > button:first-child {
        background-color: #2563EB;
        color: white;
        border: none;
        border-radius: 8px;
        padding: 0.6rem 1.2rem;
        font-size: 1.05rem;
        font-weight: 600;
        width: 100%;
        transition: all 0.2s ease;
    }
    div.stButton > button:first-child:hover {
        background-color: #1D4ED8;
        box-shadow: 0 4px 12px rgba(37, 99, 235, 0.25);
    }
    div.stButton > button:disabled {
        background-color: #93C5FD;
        color: #EFF6FF;
    }

    /* 결과 박스 스타일 */
    .result-box {
        background-color: #FFFFFF;
        border: 1px solid #BFDBFE;
        border-top: 5px solid #2563EB;
        border-radius: 10px;
        padding: 1.5rem;
        line-height: 1.8;
        color: #1E293B;
        font-size: 1.02rem;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);
        white-space: pre-wrap;
    }
</style>
""", unsafe_allow_html=True)

# 3. API 키 검증 및 클라이언트 초기화
if "gemini_api" not in st.secrets:
    st.error("⚠️ Streamlit Secrets에 `gemini_api`가 설정되어 있지 않습니다. 설정 후 다시 실행해 주세요.")
    st.stop()

client = genai.Client(api_key=st.secrets["gemini_api"])

# 4. 단어 데이터 정의 (내부 프롬프트용 뜻풀이 매핑 포함)
WORD_CATEGORIES = {
    "1. 감정 및 느낌": [
        ("감명(感銘)", "마음속에 깊이 새겨져 잊히지 않는 깊은 느낌"),
        ("경이롭다", "놀랍고 신비롭다"),
        ("벅차다", "감격이나 기쁨이 마음속에 가득 차오르다"),
        ("뿌듯하다", "흐뭇하고 만족스러운 마음이 들다"),
        ("뭉클하다", "감정이 복받쳐 가슴이 찌릿하다"),
        ("설레다", "마음이 가라앉지 않고 들떠서 두근거리다"),
        ("신선하다", "새롭고 생기가 있다"),
    ],
    "2. 배움 및 깨달음": [
        ("성찰(省察)", "자기의 마음을 반성하고 살핌"),
        ("통찰(洞察)", "예리한 관찰력으로 사물의 본질을 꿰뚫어 봄"),
        ("각성(覺醒)", "깨달아 정신을 차림"),
        ("자각(自覺)", "스스로 깨달아 앎"),
        ("일깨우다", "깨달아 알도록 가르쳐 주다"),
        ("확장되다", "생각이나 시야의 범위가 넓어지다"),
        ("재조명하다", "어떤 사실이나 현상을 새로운 시각으로 다시 살피다"),
    ],
    "3. 태도 및 다짐": [
        ("정진(精進)", "마음을 가다듬어 힘써 나아감"),
        ("도약(跳躍)", "더 높은 단계로 발전함"),
        ("원동력(原動力)", "어떤 일을 해 나갈 수 있게 하는 힘"),
        ("밑거름", "어떤 일을 이루는 데 바탕이 되는 것"),
        ("이정표(里程標)", "앞으로 나아갈 방향을 제시해 주는 기준"),
        ("내면화하다", "외부의 가치나 교훈을 자기 것으로 깊이 받아들이다"),
    ]
}

# 단어 -> 뜻 매핑 딕셔너리
WORD_MEANINGS = {
    word: desc
    for items in WORD_CATEGORIES.values()
    for word, desc in items
}

# 5. 헤더 영역
st.markdown('<div class="main-title">✍️ AI 교육 소감문 작성기</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-title">교육 내용과 핵심 키워드만 선택하면 완성도 높은 소감문을 작성해 드립니다.</div>', unsafe_allow_html=True)

# 6. 기본 정보 입력 섹션
st.markdown('<div class="section-header">1. 기본 정보 입력 (필수)</div>', unsafe_allow_html=True)
col1, col2 = st.columns([2, 1])

with col1:
    edu_title = st.text_input(
        "어떤 교육의 소감문인가요?",
        placeholder="예: 2026년 신입사원 역량 강화 워크숍, 리더십 특강 등"
    )

with col2:
    char_limit = st.number_input(
        "목표 글자수 (공백 포함)",
        min_value=100,
        max_value=3000,
        value=500,
        step=50
    )

# 7. 키워드 선택 섹션
st.markdown('<div class="section-header">2. 핵심 단어 선택 (필수: 최소 5개 ~ 최대 15개)</div>', unsafe_allow_html=True)

selected_words = []

for category, items in WORD_CATEGORIES.items():
    st.markdown(f'<div class="category-label">{category}</div>', unsafe_allow_html=True)
    cols = st.columns(4)  # 한 줄에 4개씩 깔끔하게 배치
    for idx, (word, _) in enumerate(items):
        with cols[idx % 4]:
            if st.checkbox(word, key=f"chk_{word}"):
                selected_words.append(word)
    st.write("")  # 카테고리 간 여백

# 선택 개수 실시간 안내
word_count = len(selected_words)
if word_count < 5:
    st.info(f"💡 현재 **{word_count}개** 선택됨 — 최소 **5개** 이상 선택해 주세요. ({5 - word_count}개 더 필요)")
    is_valid_count = False
elif word_count > 15:
    st.warning(f"⚠️ 현재 **{word_count}개** 선택됨 — 최대 **15개**까지만 선택할 수 있습니다. ({word_count - 15}개 해제 필요)")
    is_valid_count = False
else:
    st.success(f"✅ 현재 **{word_count}개**의 단어가 선택되었습니다. (적정 범위: 5~15개)")
    is_valid_count = True

# 8. 간단한 소감 입력 섹션 (선택사항)
st.markdown('<div class="section-header">3. 간단한 소감 메모 (선택사항)</div>', unsafe_allow_html=True)
user_memo = st.text_area(
    "추가로 반영하고 싶은 내용이 있다면 자유롭게 적어주세요. 비워두셔도 교육명과 선택하신 단어를 바탕으로 자연스럽게 작성해 드립니다.",
    placeholder="예: 강사님의 실제 사례 중심 강의가 매우 유익했고, 평소 업무 방식을 돌아보는 계기가 되었습니다. (입력하지 않아도 작성 가능)",
    height=120
)

st.write("")

# 9. 소감문 생성 실행
generate_btn = st.button(
    "✨ 소감문 생성하기",
    disabled=not is_valid_count,
    use_container_width=True
)

if generate_btn:
    if not edu_title.strip():
        st.error("📌 어떤 교육의 소감문인지 교육명을 입력해 주세요.")
    else:
        # 한자 표기 제거 후 순수 한글 단어 리스트 및 의미 가이드 구성
        clean_words_guide = []
        for w in selected_words:
            pure_word = w.split("(")[0]
            clean_words_guide.append(f"- {pure_word}: {WORD_MEANINGS[w]}")
        words_prompt_text = "\n".join(clean_words_guide)

        # 사용자 메모 유무에 따른 프롬프트 분기
        if user_memo.strip():
            memo_instruction = f"5. 사용자 메모 (이 내용을 글의 중심 뼈대와 핵심 메시지로 반영할 것):\n{user_memo.strip()}"
        else:
            memo_instruction = "5. 사용자 메모: 별도 입력 없음 (교육명과 선택한 핵심 단어들의 의미를 유기적으로 연결하여 진정성 있는 소감을 풍부하게 구성할 것)"

        prompt = f"""
당신은 진정성 있고 세련된 글을 작성하는 전문 에디터입니다.
아래 조건에 맞춰 완성도 높은 교육 소감문을 작성해 주세요.

[작성 조건]
1. 교육명: {edu_title}
2. 목표 글자수: 공백 포함 약 {char_limit}자 내외 (목표 글자수의 ±10% 이내로 분량을 정확히 맞출 것)
3. 어조 및 문체: 진중하고 정중한 존댓말('~했습니다', '~였습니다' 체)을 사용하여 자연스러운 문단으로 구성할 것. (제목이나 소제목 없이 본문만 작성)
4. 필수 포함 단어 (아래 단어들을 문맥에 맞게 자연스럽게 녹여내어 모두 사용할 것. 동사/형용사는 문맥에 따라 자연스럽게 어미 활용 가능):
{words_prompt_text}

{memo_instruction}

[출력 주의사항]
- 서론(배경 및 첫인상) - 본론(배움과 깨달음) - 결론(앞으로의 다짐)의 흐름이 자연스럽게 이어지도록 작성하세요.
- 불필요한 인사말이나 부연 설명 없이 오직 작성된 소감문 본문만 출력하세요.
"""

        with st.spinner("블루 잉크로 정성스럽게 소감문을 작성하고 있습니다..."):
            try:
                response = client.models.generate_content(
                    model="gemini-3.8-flash",
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        temperature=0.7,
                    )
                )
                result_text = response.text.strip()

                st.markdown('<div class="section-header">📄 완성된 교육 소감문</div>', unsafe_allow_html=True)
                st.markdown(f'<div class="result-box">{result_text}</div>', unsafe_allow_html=True)

                # 실제 글자수 안내 및 복사 편의 기능
                actual_len = len(result_text)
                st.caption(f"📊 작성된 글자수: 공백 포함 **{actual_len}자** / 공백 제외 **{len(result_text.replace(' ', '').replace(chr(10), ''))}자** (목표: {char_limit}자)")

                with st.expander("📋 텍스트 한 번에 복사하기"):
                    st.code(result_text, language=None)

            except Exception as e:
                st.error(f"소감문 생성 중 오류가 발생했습니다: {e}")
