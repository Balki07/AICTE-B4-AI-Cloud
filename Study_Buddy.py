import streamlit as st
from google import genai
from google.genai import types
from pydantic import BaseModel, Field
from typing import List

# ====================================================================
# --- CONFIGURATION & CLIENT INITIALIZATION ---
# ====================================================================

# 1. Check if the API key is set in Streamlit Secrets
if "GEMINI_API_KEY" not in st.secrets:
    st.error("FATAL ERROR: Gemini API Key not found in Streamlit Secrets.")
    st.markdown(
        "Please go to your app settings (top right), select **Secrets**, and add "
        "`GEMINI_API_KEY = \"YOUR_KEY_HERE\"`."
    )
    st.stop()

# 2. Get the key and set the model
DEPLOYMENT_API_KEY = st.secrets["GEMINI_API_KEY"]
MODEL = 'gemini-2.5-flash'

# 3. Initialize the Client
try:
    CLIENT = genai.Client(api_key=DEPLOYMENT_API_KEY)
except Exception as e:
    st.error(f"FATAL ERROR: Could not initialize Gemini client. Check your key. Details: {e}")
    st.stop()


# --- Pydantic Schemas for Structured Quiz Output ---
class QuizItem(BaseModel):
    """Schema for a single multiple-choice question."""
    question: str = Field(description="The question text.")
    options: List[str] = Field(description="A list of 4 possible answers.")
    answer: str = Field(description="The correct answer from the options list.")
    explanation: str = Field(description="A brief explanation for the correct answer.")

class Quiz(BaseModel):
    """Schema for the complete list of quiz questions."""
    title: str = Field(description="A title for the quiz.")
    questions: List[QuizItem]


# --- Core AI Functions ---

@st.cache_data(show_spinner="🚀 Generating explanation...")
def explain_concept(topic: str) -> str:
    """Explains a complex topic in simple terms."""
    prompt = f"""
    You are an expert tutor. Explain the topic: '{topic}' in simple, 
    easy-to-understand terms, using analogies where possible. Provide the explanation in clear paragraphs.
    """
    try:
        response = CLIENT.models.generate_content(model=MODEL, contents=prompt)
        return response.text
    except Exception as e:
        return f"An API Error Occurred. Details: {e}"

@st.cache_data(show_spinner="📝 Condensing notes into key takeaways...")
def summarize_notes(notes: str) -> str:
    """Summarizes a block of study notes."""
    prompt = f"""
    You are a meticulous study assistant. Read the following notes and 
    extract the most important concepts and key takeaways. Present the 
    summary in a concise, bulleted list using markdown formatting.
    """
    try:
        response = CLIENT.models.generate_content(model=MODEL, contents=prompt)
        return response.text
    except Exception as e:
        return f"An API Error Occurred. Details: {e}"

@st.cache_data(show_spinner="💡 Generating quiz questions...")
def generate_quiz(topic: str, num_questions: int) -> dict:
    """Generates a multiple-choice quiz using structured JSON output."""
    prompt = f"""
    You are a quiz master. Generate a quiz of exactly {num_questions} 
    multiple-choice questions about the topic: '{topic}'. 
    Ensure your output strictly follows the JSON schema provided.
    """
    try:
        response = CLIENT.models.generate_content(
            model=MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=Quiz,
            ),
        )
        quiz_data = Quiz.model_validate_json(response.text)
        return quiz_data.model_dump()
    except Exception as e:
        return {"error": f"An API or Parsing Error Occurred. Try simplifying the topic. Details: {e}"}


# ====================================================================
# --- Streamlit Interface ---
# ====================================================================

st.set_page_config(
    page_title="🤖 AI-Powered Study Buddy",
    layout="wide",
)

st.title("🧠 AI-Powered Study Buddy")
st.markdown("Your personal AI tutor for explanations, summaries, and quizzes, powered by **Gemini**.")
st.markdown("---")

tool_selection = st.sidebar.radio(
    "Select a Study Tool:",
    ["1. Explain a Concept", "2. Summarize Notes", "3. Generate a Quiz"]
)


if tool_selection == "1. Explain a Concept":
    st.header("1. Simple Concept Explanation")
    
    topic = st.text_input(
        "Enter the topic you need explained:",
        placeholder="e.g., 'Blockchain trilemma' or 'Newton's laws'"
    )
    
    if st.button("Explain Topic", type="primary"):
        if len(topic.strip()) < 5:
            st.warning("Please enter a more descriptive topic (at least 5 characters).")
        else:
            explanation = explain_concept(topic)
            st.subheader(f"Explanation of: {topic}")
            st.markdown(explanation)


elif tool_selection == "2. Summarize Notes":
    st.header("2. Study Note Summarizer")
    
    notes = st.text_area(
        "Paste your study notes or a block of text here:",
        height=300,
        placeholder="Paste a paragraph or a few pages of text here..."
    )
    
    if st.button("Summarize Notes", type="primary"):
        if len(notes.strip()) < 50:
            st.warning("Please paste at least 50 characters of notes to summarize.")
        else:
            summary = summarize_notes(notes)
            st.subheader("Key Takeaways Summary")
            st.info(summary)


elif tool_selection == "3. Generate a Quiz":
    st.header("3. Quiz Generator")
    
    col1, col2 = st.columns(2)
    with col1:
        quiz_topic = st.text_input(
            "Topic for the multiple-choice quiz:",
            placeholder="e.g., 'Photosynthesis' or 'Python Generators'"
        )
    with col2:
        num_questions = st.number_input(
            "Number of questions:", 
            min_value=1, 
            max_value=10, 
            value=3, 
            step=1
        )
        
    if st.button("Generate Quiz", type="primary"):
        if len(quiz_topic.strip()) < 5:
            st.warning("Please enter a more descriptive topic for the quiz (at least 5 characters).")
        else:
            quiz_data = generate_quiz(quiz_topic, int(num_questions))
            
            if "error" in quiz_data:
                st.error(f"Quiz Generation Error: {quiz_data['error']}")
            else:
                st.subheader(quiz_data.get('title', 'Generated Quiz'))
                
                for i, q_item in enumerate(quiz_data['questions']):
                    st.markdown(f"**Q{i+1}:** {q_item['question']}")
                    
                    options_list = [f"{chr(65+j)}. {option}" for j, option in enumerate(q_item['options'])]
                    st.markdown("\n".join(options_list))
                    
                    with st.expander(f"Show Answer and Explanation for Q{i+1}"):
                        st.success(f"**Correct Answer:** {q_item['answer']}")
                        st.markdown(f"**Explanation:** {q_item['explanation']}")
                    
                    st.markdown("---")
