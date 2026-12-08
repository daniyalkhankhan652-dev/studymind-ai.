
import streamlit as st
import os
import fitz
import sqlite3
from google import genai

st.set_page_config(
    page_title="StudyMind AI",
    page_icon="🧠",
    layout="wide"
)

# GEMINI CONFIGURATION
API_KEY = st.secrets.get(
    "GEMINI_API_KEY",
    os.getenv("GEMINI_API_KEY", "")
)

client = genai.Client(api_key=API_KEY) if API_KEY else None

# DATABASE
conn = sqlite3.connect("studymind.db", check_same_thread=False)

conn.execute("""
CREATE TABLE IF NOT EXISTS sources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    content TEXT
)
""")

conn.execute("""
CREATE TABLE IF NOT EXISTS notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT,
    content TEXT
)
""")

conn.commit()

# DESIGN
st.markdown("""
<style>
.stApp {
    background: #101522;
    color: white;
}
section[data-testid="stSidebar"] {
    background: #171e30;
}
h1, h2, h3 {
    color: #b8a5ff;
}
.stButton button {
    background: #7562dc;
    color: white;
    border-radius: 12px;
    border: none;
}
</style>
""", unsafe_allow_html=True)

# SIDEBAR
with st.sidebar:
    st.title("🧠 StudyMind AI")
    st.caption("Your AI research assistant")

    page = st.radio(
        "Navigation",
        ["Notebook", "Sources", "Studio", "My Notes"]
    )

st.title("🧠 StudyMind AI")
st.caption("Research smarter. Learn faster.")

# AI FUNCTION
def ai_response(prompt):
    if not client:
        return "Please add your Gemini API key in Streamlit Secrets."

    response = client.models.generate_content(
       model="gemini-3.5-flash-lite",
        contents=prompt
    )

    return response.text or "No response generated."

# PDF READER
def extract_pdf(file):
    pdf = fitz.open(
        stream=file.read(),
        filetype="pdf"
    )

    return "\n".join(
        page.get_text() for page in pdf
    )

# SOURCES
def get_sources():
    return conn.execute(
        "SELECT name, content FROM sources"
    ).fetchall()

# NOTEBOOK PAGE
if page == "Notebook":
    st.header("💬 AI Research Chat")

    sources = get_sources()

    question = st.chat_input(
        "Ask your notebook anything..."
    )

    if question:
        if not sources:
            st.warning("Upload a source first.")
        else:
            context = "\n\n".join(
                f"Source: {name}\n{content[:15000]}"
                for name, content in sources
            )

            with st.spinner("Thinking..."):
                try:
                    answer = ai_response(f"""
Answer using only the supplied documents.
Cite sources by their names.
If information is missing, say so.

DOCUMENTS:
{context}

QUESTION:
{question}
""")

                    st.markdown("### Answer")
                    st.write(answer)

                    if st.button("📌 Save answer"):
                        conn.execute(
                            "INSERT INTO notes(title,content) VALUES(?,?)",
                            (question, answer)
                        )
                        conn.commit()
                        st.success("Answer saved!")

                except Exception as e:
                    st.error(f"AI Error: {e}")

# SOURCES PAGE
if page == "Sources":
    st.header("📚 Your Sources")

    uploaded = st.file_uploader(
        "Upload PDF documents",
        type=["pdf"],
        accept_multiple_files=True
    )

    if st.button("Import Sources"):
        if uploaded:
            for file in uploaded:
                try:
                    content = extract_pdf(file)

                    conn.execute(
                        "INSERT INTO sources(name,content) VALUES(?,?)",
                        (file.name, content)
                    )

                except Exception as e:
                    st.error(f"{file.name}: {e}")

            conn.commit()
            st.success("Sources imported!")
            st.rerun()

    for name, content in get_sources():
        with st.expander("📄 " + name):
            st.write(content[:1500])
            st.caption(f"{len(content)} characters")

# STUDIO PAGE
if page == "Studio":
    st.header("✨ AI Studio")

    sources = get_sources()

    tool = st.selectbox(
        "Choose a learning tool",
        [
            "Summary",
            "Study Guide",
            "Flashcards",
            "Quiz",
            "Mind Map"
        ]
    )

    if st.button("Generate"):
        if not sources:
            st.warning("Upload sources first.")
        else:
            context = "\n\n".join(
                f"Source: {name}\n{content[:12000]}"
                for name, content in sources
            )

            with st.spinner("Creating your material..."):
                try:
                    result = ai_response(f"""
Create a detailed {tool} using only these sources.

Do not invent facts.

SOURCES:
{context}
""")

                    st.session_state["generated"] = result

                except Exception as e:
                    st.error(f"AI Error: {e}")

    if "generated" in st.session_state:
        st.markdown("### Your generated material")
        st.markdown(st.session_state["generated"])

        st.download_button(
            "⬇️ Download",
            st.session_state["generated"],
            file_name="study_material.md"
        )

# NOTES PAGE
if page == "My Notes":
    st.header("📒 My Saved Notes")

    notes = conn.execute(
        "SELECT title,content FROM notes ORDER BY id DESC"
    ).fetchall()

    if not notes:
        st.info("No saved notes yet.")

    for title, content in notes:
        with st.expander(title):
            st.markdown(content)

st.divider()
st.caption("StudyMind AI | Powered by Gemini 2.0 Flash")
