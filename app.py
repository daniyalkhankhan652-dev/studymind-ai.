
import streamlit as st
import os
import fitz
import sqlite3
from google import genai
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(
    page_title="StudyMind AI",
    page_icon="🧠",
    layout="wide"
)

# AI CONFIGURATION
API_KEY = st.secrets.get(
    "GEMINI_API_KEY",
    os.getenv("GEMINI_API_KEY", "")
)

if API_KEY:
    client = genai.Client(api_key=API_KEY)
else:
    client = None

# DATABASE
conn = sqlite3.connect("studymind.db", check_same_thread=False)
conn.execute("""
CREATE TABLE IF NOT EXISTS sources (
    id INTEGER PRIMARY KEY,
    name TEXT,
    content TEXT
)
""")
conn.execute("""
CREATE TABLE IF NOT EXISTS notes (
    id INTEGER PRIMARY KEY,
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

# DOCUMENT UPLOAD
def extract_pdf(file):
    pdf = fitz.open(stream=file.read(), filetype="pdf")
    return "\n".join(p.get_text() for p in pdf)

def get_sources():
    return conn.execute(
        "SELECT name, content FROM sources"
    ).fetchall()

def ai_response(prompt):
    if not client:
        return "Please add your Gemini API key in Streamlit Secrets."
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt
    )
    return response.text

if page == "Notebook":
    st.header("Welcome to your notebook")
    st.write("Upload your learning materials and chat with AI.")

    question = st.chat_input("Ask your notebook anything...")

    if question:
        sources = get_sources()
        if not sources:
            st.warning("Upload a source first.")
        else:
            context = "\n\n".join(
                f"Source: {name}\n{content[:15000]}"
                for name, content in sources
            )

            with st.spinner("Thinking..."):
                answer = ai_response(f"""
                Answer using only these documents.
                Cite sources by their names.
                If information is missing, say so.

                DOCUMENTS:
                {context}

                QUESTION:
                {question}
                """)

            st.markdown("### Answer")
            st.write(answer)

            if st.button("Save answer"):
                conn.execute(
                    "INSERT INTO notes(title,content) VALUES(?,?)",
                    (question, answer)
                )
                conn.commit()
                st.success("Answer saved!") 
                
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
                content = extract_pdf(file)
                conn.execute(
                    "INSERT INTO sources(name,content) VALUES(?,?)",
                    (file.name, content)
                )
            conn.commit()
            st.success("Sources imported!")
            st.rerun()

    for name, content in get_sources():
        with st.expander(name):
            st.write(content[:1500])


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
                f"{name}\n{content[:12000]}"
                for name, content in sources
            )

            with st.spinner("Creating your material..."):
                result = ai_response(f"""
                Create a {tool} using only these sources.

                Include accurate information.
                Do not invent facts.

                SOURCES:
                {context}
                """)

            st.markdown("### Your generated material")
            st.markdown(result)

            st.download_button(
                "Download",
                result,
                file_name=f"{tool.lower().replace(' ', '_')}.md"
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

