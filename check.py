import streamlit as st
import google.generativeai as genai

st.title("🚑 내 키 진단하기")

# 1. secrets.toml에서 키를 가져옵니다.
try:
    api_key = st.secrets["GEMINI_API_KEY"]
    genai.configure(api_key=api_key)
    st.success("✅ secrets.toml 파일에서 키를 찾았습니다!")
except Exception as e:
    st.error(f"❌ 키를 찾을 수 없습니다. secrets.toml 파일을 확인하세요.\n에러: {e}")
    st.stop()

# 2. 버튼을 누르면 연결 테스트
if st.button("내 키로 쓸 수 있는 모델 검색"):
    try:
        st.info("🔍 구글 서버와 통신 중...")
        
        available_models = []
        for m in genai.list_models():
            if 'generateContent' in m.supported_generation_methods:
                available_models.append(m.name)
        
        if available_models:
            st.success(f"🎉 연결 성공! 사용 가능한 모델 {len(available_models)}개를 찾았습니다.")
            for model_name in available_models:
                st.code(model_name)
            st.write("👉 위 모델 이름 중 하나를 복사해서 app.py에 사용하세요.")
        else:
            st.warning("연결은 됐지만, 사용할 수 있는 모델이 없습니다.")
            
    except Exception as e:
        st.error(f"🚨 연결 실패! 키가 정확한지 확인하세요.\n에러 메세지: {e}")