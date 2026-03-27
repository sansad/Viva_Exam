import streamlit as st
from google import genai
import json
import pandas as pd
import time
from datetime import datetime
import os

# --- 1. CONFIGURATION ---
# Replace with your actual key from Google AI Studio
API_KEY = st.secrets["GEMINI_API_KEY"]
client = genai.Client(api_key=API_KEY)
MODEL_ID = "gemini-2.5-flash"
CSV_FILE = "viva_records_2026.csv"

# Simple Topic-Based Dictionary
LAB_EXERCISES = {
    "File Operations": "Focus on open(), read(), write(), append(), and with-blocks.",
    "NumPy Library": "Focus on np.array, shape, reshape, slicing, and basic math.",
    "Python Classes and Objects": "Focus on __init__, self, methods, and instantiation.",
    "Exception Handling": "Focus on try, except, finally, and common error types.",
    "Data Structures (List/Dict/Set)": "Focus on comprehension, methods, and key-value pairs.",
    "Functions and Lambdas": "Focus on arguments, return values, and anonymous functions."
}

def save_to_csv(data):
    df = pd.DataFrame([data])
    file_exists = os.path.isfile(CSV_FILE)
    df.to_csv(CSV_FILE, mode='a', index=False, header=not file_exists)

# --- 2. UI SETUP ---
st.set_page_config(page_title="B.Tech AI Viva", layout="centered")
st.title("🎓 B.Tech Python Lab: AI Viva Voce")

# Initialize Session States
if 'viva_started' not in st.session_state:
    st.session_state.viva_started = False
if 'viva_completed' not in st.session_state:
    st.session_state.viva_completed = False
if 'questions' not in st.session_state:
    st.session_state.questions = []

# --- 3. REGISTRATION PHASE ---
if not st.session_state.viva_started and not st.session_state.viva_completed:
    with st.container():
        name = st.text_input("Student Name")
        roll = st.text_input("Roll Number")
        selected_topic = st.selectbox("Select Lab Topic:", list(LAB_EXERCISES.keys()))

    if st.button("Start Viva") and name and roll:
        with st.spinner(f"AI is generating questions for {selected_topic}..."):
            # Prompting the AI using only the topic name
            prompt = """
            Act as a Technical Examiner for B.Tech students. 
            Topic: {}. 
            Context: {}.
            Generate 10 unique MCQs. 
            Return ONLY a JSON list: [{{"question": "...", "options": ["A", "B", "C", "D"], "answer": "Correct Option Text"}}]
            """.format(selected_topic, LAB_EXERCISES[selected_topic])

            try:
                response = client.models.generate_content(model=MODEL_ID, contents=prompt)
                clean_json = response.text.replace('```json', '').replace('```', '').strip()
                st.session_state.questions = json.loads(clean_json)
                st.session_state.viva_started = True
                st.session_state.start_time = time.time()
                st.session_state.student_info = {"name": name, "roll": roll, "topic": selected_topic}
                st.rerun()
            except Exception as e:
                st.error(f"Error connecting to AI: {e}")

# --- 4. VIVA PHASE ---
elif st.session_state.viva_started and not st.session_state.viva_completed:
    # Timer logic (10 Minutes)
    elapsed = time.time() - st.session_state.start_time
    remaining = max(0, 600 - int(elapsed))
    
    st.sidebar.header("Exam in Progress")
    st.sidebar.write(f"**Student:** {st.session_state.student_info['name']}")
    st.sidebar.metric("Time Remaining", f"{remaining // 60}m {remaining % 60}s")

    if remaining <= 0:
        st.warning("Time is up! Please submit now.")

    with st.form("viva_form"):
        user_answers = []
        for i, q in enumerate(st.session_state.questions):
            st.write(f"**Q{i+1}: {q['question']}**")
            ans = st.radio("Select an option:", q['options'], key=f"q{i}", index=None, label_visibility="collapsed")
            user_answers.append(ans)
        
        submitted = st.form_submit_button("Submit Final Viva")
        
        if submitted or remaining <= 0:
            score = sum(1 for i, q in enumerate(st.session_state.questions) if user_answers[i] == q['answer'])
            
            # Prepare Data for CSV
            result_data = {
                "Timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "Name": st.session_state.student_info['name'],
                "Roll": st.session_state.student_info['roll'],
                "Topic": st.session_state.student_info['topic'],
                "Score": f"{score}/10",
                "Duration_Sec": int(elapsed)
            }
            save_to_csv(result_data)
            
            st.session_state.final_score = score
            st.session_state.viva_completed = True
            st.session_state.viva_started = False
            st.rerun()

# --- 5. RESULT & LOGOUT ---
else:
    st.balloons()
    st.success(f"Viva Completed, {st.session_state.student_info['name']}!")
    st.header(f"Your Score: {st.session_state.final_score} / 10")
    
    if st.button("Logout for Next Student"):
        for key in list(st.session_state.keys()):
            del st.session_state[key]
        st.rerun()

# --- 6. ADMIN SECTION (Very bottom of the file) ---
st.divider() # Adds a visual line
with st.expander("Instructor Dashboard (Password Protected)"):
    admin_pass = st.text_input("Admin Password", type="password")
    if admin_pass == "1234": # Change this to your choice
        # If using local CSV as backup
        if os.path.exists("viva_records_2026.csv"):
            df = pd.read_csv("viva_records_2026.csv")
            st.dataframe(df)
            st.download_button("Download CSV", df.to_csv(index=False), "results.csv")
        else:
            st.info("No local records yet. Check Google Sheets.")
