import streamlit as st
import google.generativeai as genai
from PIL import Image
import time
import random
import uuid
import json
import os

# 1. API 키 및 모델 설정
genai.configure(api_key=st.secrets["GEMINI_API_KEY"])
model = genai.GenerativeModel('gemini-2.5-flash')

# --- 2. 로컬 저장 기능 관련 함수 ---
SAVE_FILE = "chat_history.json"

def save_to_local(data):
    """대화 데이터를 JSON 파일로 저장 (이미지 객체는 제외하고 텍스트만 저장)"""
    serializable_data = {}
    for s_id, s_info in data.items():
        serializable_data[s_id] = {
            "title": s_info["title"],
            "messages": [
                {k: v for k, v in msg.items() if k != "image"} # 이미지 객체는 JSON 저장 불가하므로 제외
                for msg in s_info["messages"]
            ]
        }
    with open(SAVE_FILE, "w", encoding="utf-8") as f:
        json.dump(serializable_data, f, ensure_ascii=False, indent=4)

def load_from_local():
    """로컬 JSON 파일에서 데이터 불러오기"""
    if os.path.exists(SAVE_FILE):
        try:
            with open(SAVE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return None
    return None

# 3. 페이지 설정
st.set_page_config(page_title="CityzenHDM AI", page_icon="mancity.png", layout="wide")
st.title("⚽ CityzenHDM Chatbot")

# 4. 세션 상태 초기화 (로컬 파일 우선 로드)
if "sessions" not in st.session_state:
    loaded_data = load_from_local()
    if loaded_data:
        st.session_state.sessions = loaded_data
        st.session_state.current_session_id = list(loaded_data.keys())[0]
    else:
        new_id = str(uuid.uuid4())
        st.session_state.sessions = {new_id: {"title": "새로운 대화", "messages": []}}
        st.session_state.current_session_id = new_id

current_id = st.session_state.current_session_id
current_messages = st.session_state.sessions[current_id]["messages"]

# --- 5. 사이드바 구성 ---
with st.sidebar:
    st.image("mancity.png", width=100)
    st.header("CityzenHDM")
    
    if st.button("➕ 새로운 대화 시작", use_container_width=True):
        new_id = str(uuid.uuid4())
        st.session_state.sessions[new_id] = {"title": "새로운 대화", "messages": []}
        st.session_state.current_session_id = new_id
        save_to_local(st.session_state.sessions) # 상태 변경 시 저장
        st.rerun()

    st.markdown("---")
    st.caption("대화 목록 (자동 저장됨)")

    for s_id in reversed(list(st.session_state.sessions.keys())):
        title = st.session_state.sessions[s_id]["title"]
        if st.button(f"💬 {title}", key=s_id, use_container_width=True):
            st.session_state.current_session_id = s_id
            st.rerun()
            
    if st.button("🗑️ 모든 기록 삭제", type="primary", use_container_width=True):
        if os.path.exists(SAVE_FILE):
            os.remove(SAVE_FILE)
        st.session_state.sessions = {}
        new_id = str(uuid.uuid4())
        st.session_state.sessions[new_id] = {"title": "새로운 대화", "messages": []}
        st.session_state.current_session_id = new_id
        st.rerun()

# 6. 대화 내용 표시
for message in current_messages:
    icon = "mancity.png" if message["role"] == "assistant" else None
    with st.chat_message(message["role"], avatar=icon):
        st.markdown(message["content"])

# --- 7. 하단 입력 섹션 ---
with st.container():
    with st.popover("➕", help="사진 첨부"):
        uploaded_file = st.file_uploader("이미지를 선택하세요", type=["jpg", "jpeg", "png"])

    if prompt := st.chat_input("CityzenHDM에게 메시지를 입력하세요..."):
        # 사용자 메시지 처리
        user_msg = {"role": "user", "content": prompt}
        img = None
        if uploaded_file:
            img = Image.open(uploaded_file)
            # 이미지는 세션에만 임시 표시 (용량 문제로 JSON 저장에서는 제외됨)
        
        st.session_state.sessions[current_id]["messages"].append(user_msg)
        with st.chat_message("user"):
            st.markdown(prompt)
            if img: st.image(img)

        # 8. AI 답변 생성 및 지수 백오프
        with st.chat_message("assistant", avatar="mancity.png"):
            message_placeholder = st.empty()
            input_data = [prompt]
            if img: input_data.append(img)
            
            max_retries, base_delay, ai_response = 3, 2, ""
            
            for i in range(max_retries + 1):
                try:
                    with st.spinner("CityzenHDM이 분석 중..."):
                        time.sleep(1)
                        response = model.generate_content(input_data)
                        ai_response = response.text
                        message_placeholder.markdown(ai_response)
                        st.session_state.sessions[current_id]["messages"].append({"role": "assistant", "content": ai_response})
                        break 
                except Exception as e:
                    if "429" in str(e) and i < max_retries:
                        wait_time = (base_delay * (2 ** i)) + random.uniform(0, 1)
                        time.sleep(wait_time)
                    else:
                        st.error(f"오류 발생: {e}")
                        break
            
            # 9. 제목 자동 생성 및 로컬 저장
            if ai_response and len(st.session_state.sessions[current_id]["messages"]) == 2:
                try:
                    summary_prompt = f"다음 질문의 핵심을 10자 이내 제목으로 요약해줘: {prompt}"
                    title_res = model.generate_content(summary_prompt)
                    st.session_state.sessions[current_id]["title"] = title_res.text.strip()
                except: pass
            
            # 대화가 끝날 때마다 로컬 파일에 쓰기
            save_to_local(st.session_state.sessions)
            st.rerun() # 제목 갱신 등을 위해 리런