import streamlit as st
import ollama
import json
import re
import os
import base64
from PIL import Image
import io
from pypdf import PdfReader
from datetime import datetime, timedelta
from openai import OpenAI
from dotenv import load_dotenv

# Load API Key from .env
load_dotenv()

st.set_page_config(page_title="CityU AI Deadline Assistant", layout="wide")
st.title("🎓 AI Academic Deadline Assistant")
st.write("Upload a screenshot, PDF, or paste text. The AI will extract tasks and organize them chronologically.")

# ================= Local Storage Logic =================
SAVE_FILE = "saved_schedule.json"

def load_data():
    if os.path.exists(SAVE_FILE):
        with open(SAVE_FILE, "r", encoding="utf-8") as f:
            try:
                return json.load(f)
            except:
                return []
    return []

def save_data(tasks):
    with open(SAVE_FILE, "w", encoding="utf-8") as f:
        json.dump(tasks, f, ensure_ascii=False, indent=2)

def merge_and_save_data(new_tasks):
    current_tasks = load_data()
    task_dict = {(t.get('task'), t.get('date'), t.get('time', 'N/A')): t for t in current_tasks}
    for nt in new_tasks:
        if 'time' not in nt:
            nt['time'] = "N/A"
        task_dict[(nt.get('task'), nt.get('date'), nt.get('time'))] = nt
    merged_tasks = list(task_dict.values())
    save_data(merged_tasks)
    return merged_tasks
# ===============================================

if 'extracted_tasks' not in st.session_state:
    st.session_state['extracted_tasks'] = load_data()

with st.sidebar:
    st.header("⚙️ Engine Settings")
    engine_choice = st.radio("Select AI Engine:", ["GLM Cloud API (Smart & Fast)", "Local Ollama (Private & Free)"])
    
    st.divider()
    
    st.header("📥 Input Options")
    input_method = st.radio("Choose input method:", ["Upload Image", "Upload PDF", "Paste Text"])
    
    uploaded_file = None
    text_input = ""
    
    if input_method == "Upload Image":
        uploaded_file = st.file_uploader("Choose an image", type=["png", "jpg", "jpeg"])
    elif input_method == "Upload PDF":
        uploaded_file = st.file_uploader("Choose a PDF file", type=["pdf"])
    else:
        text_input = st.text_area("Paste your text here", height=200)
        
    st.divider()
    if st.button("🗑️ Clear All Data"):
        save_data([])
        st.session_state['extracted_tasks'] = []
        st.rerun()

if (uploaded_file is not None) or (text_input != ""):
    
    content_to_process = None
    is_image = False

    if input_method == "Upload Image" and uploaded_file:
        image = Image.open(uploaded_file)
        st.image(image, caption="Uploaded Image", use_container_width=True)
        img_bytes = io.BytesIO()
        image.save(img_bytes, format='JPEG')
        content_to_process = img_bytes.getvalue()
        is_image = True
        
    elif input_method == "Upload PDF" and uploaded_file:
        st.info("PDF Uploaded. Extracting text...")
        pdf = PdfReader(uploaded_file)
        text = ""
        for page in pdf.pages:
            text += page.extract_text() + "\n"
        
        # Dynamic truncation based on engine
        if "Local" in engine_choice:
            content_to_process = text[:1500] 
        else:
            content_to_process = text[:50000] 
        is_image = False
        
    elif input_method == "Paste Text" and text_input:
        content_to_process = text_input
        is_image = False

    if st.button("🚀 Process"):
        with st.spinner(f"AI ({engine_choice.split(' ')[0]}) is analyzing..."):
            
            today = datetime.now()
            current_date_str = today.strftime("%Y-%m-%d")
            days_ahead = 7 - today.weekday() if today.weekday() != 0 else 7
            next_monday_str = (today + timedelta(days=days_ahead)).strftime("%Y-%m-%d")
            
            # Unified English Prompt
                        
            prompt_text = f"""
            You are an academic assistant. Today is {current_date_str}.
            "next Monday" is exactly {next_monday_str}.
            
            Extract academic tasks from the content below.
            
            Rules:
            1. If there is a date or time (e.g., "Nov 15", "tomorrow", "Every Wednesday 09:00"), extract it.
            2. If the text says "read chapter 3" or "bring ID" but has NO date, DO NOT extract it. Return empty [].
            3. Set date to YYYY-MM-DD (or "Every [Day]" for classes).
            4. If the task contains "midterm", "final", or "exam", type MUST be "exam".
            
            Example 1:
            Text: "Midterm exam on 2026-10-15. Group meeting tomorrow."
            Output: [{{"task": "Midterm exam", "date": "2026-10-15", "time": "N/A", "type": "exam"}}, {{"task": "Group meeting", "date": "{current_date_str}", "time": "N/A", "type": "meeting"}}]
            
            Example 2:
            Text: "Please read chapter 3 before next class."
            Output: []
            
            Now, analyze this text/image and output ONLY a valid JSON array. No explanations.
            Format: [ {{"task": "Name", "date": "YYYY-MM-DD", "time": "N/A", "type": "exam/assignment/quiz/meeting/class"}} ]
            
            Content:
            """

            try:
                # ================= Cloud GLM Logic =================
                if "GLM" in engine_choice:
                    client = OpenAI(
                        api_key=os.getenv("ZHIPU_API_KEY"),
                        base_url="https://open.bigmodel.cn/api/paas/v4/"
                    )
                    
                    messages = [{"role": "user", "content": prompt_text}]
                    
                    if is_image:
                        base64_image = base64.b64encode(content_to_process).decode('utf-8')
                        messages[0]["content"] = [
                            {"type": "text", "text": prompt_text},
                            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}}
                        ]
                        model_to_use = "glm-4v-flash" 
                    else:
                        messages[0]["content"] += content_to_process
                        model_to_use = "glm-4-flash" 
                    
                    response = client.chat.completions.create(
                        model=model_to_use,
                        messages=messages
                    )
                    raw_output = response.choices[0].message.content.strip()

                # ================= Local Ollama Logic =================
                else:
                    if is_image:
                        model_name = 'qwen3-vl:4b'
                        messages = [{'role': 'user', 'content': prompt_text, 'images': [content_to_process]}]
                    else:
                        model_name = 'qwen2.5:3b'
                        messages = [{'role': 'user', 'content': prompt_text + content_to_process}]
                    
                    response = ollama.chat(model=model_name, messages=messages)
                    raw_output = response.get('message', {}).get('content', '').strip()

                # ================= Parsing & Saving =================
                if not raw_output:
                    st.warning("⚠️ AI did not return any content.")
                else:
                    json_match = re.search(r'\[.*\]', raw_output, re.DOTALL)
                    json_str = json_match.group(0) if json_match else raw_output
                    
                    try:
                        tasks = json.loads(json_str)
                        if tasks:
                            merged = merge_and_save_data(tasks)
                            st.session_state['extracted_tasks'] = merged
                            st.success(f"✅ Successfully extracted and merged! You now have {len(merged)} tasks in your schedule.")
                        else:
                            st.info("💡 AI analysis complete, but no new tasks were found.")
                    except Exception as e:
                        st.error(f"Failed to parse JSON. Error: {e}")
                        st.code(raw_output)

            except Exception as e:
                st.error(f"System Error: {e}")
                st.info("If it's a GLM error, please check if your API Key is correctly set in the .env file.")

    # ================= Display Table =================
    if 'extracted_tasks' in st.session_state and st.session_state['extracted_tasks']:
        st.subheader("📅 Your Saved Schedule")
        sorted_tasks = sorted(st.session_state['extracted_tasks'], key=lambda x: x.get('date', '9999-12-31'))
        
        display_tasks = []
        for task in sorted_tasks:
            new_task = task.copy()
            
            # Append time if available and not "N/A"
            time_str = new_task.get('time', '')
            if time_str and time_str != "N/A" and ":" in time_str:
                new_task['task'] = f"{new_task['task']} [{time_str}]"
                
            # Append Week number
            date_str = new_task.get('date', '')
            try:
                task_date = datetime.strptime(date_str, "%Y-%m-%d")
                semester_start = datetime(2026, 9, 7) 
                days_diff = (task_date - semester_start).days
                if days_diff >= 0:
                    week_num = (days_diff // 7) + 1
                    new_task['date'] = f"{date_str} (Week {week_num})"
            except ValueError:
                pass
            display_tasks.append(new_task)

        st.table(display_tasks)
        
        st.subheader("💬 Ask Questions About Your Schedule")
        user_question = st.text_input("E.g., What do I have due in Week 8?")
        if user_question:
            with st.spinner("Thinking..."):
                context = json.dumps(display_tasks) 
                qa_prompt = f"Here is my schedule data:\n{context}\n\nAnswer my question based ONLY on this data: {user_question}"
                
                try:
                    if "GLM" in engine_choice:
                        client = OpenAI(api_key=os.getenv("ZHIPU_API_KEY"), base_url="https://open.bigmodel.cn/api/paas/v4/")
                        qa_response = client.chat.completions.create(
                            model="glm-4-flash",
                            messages=[{"role": "user", "content": qa_prompt}]
                        )
                        st.write(qa_response.choices[0].message.content)
                    else:
                        qa_response = ollama.chat(model='qwen2.5:3b', messages=[{'role': 'user', 'content': qa_prompt}])
                        st.write(qa_response['message']['content'])
                except Exception as e:
                    st.error(f"Q&A Failed: {e}")

else:
    st.info("👈 Please provide an input from the sidebar to start.")