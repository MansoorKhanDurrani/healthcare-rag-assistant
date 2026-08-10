import streamlit as st
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent / "src"))
from generate import answer_question

st.set_page_config(page_title="Healthcare RAG Assistant", page_icon="🏥", layout="centered")

st.title("🏥 Healthcare RAG Assistant")
st.caption("Ask questions about WHO health guidelines — HIV, bloodstream infections, and reproductive health (cervical cancer, contraceptive use). Answers are grounded strictly in the source documents, with citations.")

st.divider()

query = st.text_input("Ask a question:", placeholder="e.g. What are the recommendations for cervical cancer screening?")

if st.button("Get Answer", type="primary") and query:
    with st.spinner("Retrieving relevant guidelines and generating answer..."):
        result = answer_question(query)

    st.subheader("Answer")
    st.write(result["answer"])

    if result["grounded"]:
        st.subheader("Sources")
        seen = set()
        for s in result["sources"]:
            key = (s["source"], s["page"])
            if key not in seen:
                seen.add(key)
                st.markdown(f"- **{s['source']}**, page {s['page']}")

st.divider()
st.caption("⚠️ This tool provides information from WHO guidelines for reference purposes only. It is not a substitute for professional medical advice, diagnosis, or treatment.")