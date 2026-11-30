# CityU AI Academic Deadline Assistant

An AI-powered, multi-modal web application designed for CityU students. It automatically extracts, organizes, and manages academic deadlines from unstructured course announcements, PDFs, and timetable images.

## 🌟 Key Features
- **Multi-Modal Input:** Supports pasting raw text, uploading PDF files, and uploading images (such as Canvas screenshots or examination timetables).
- **Dual-Engine Architecture:** You can switch between a Local Engine and a Cloud Engine in the app's sidebar.
  - **Local Engine (Private & Free):** Uses Ollama (Qwen 3B/4B) running locally on your machine. Your data never leaves your computer.
  - **Cloud Engine (Smart & Fast):** Connects to the Zhipu GLM API for handling long documents and dense visual tables.
- **Temporal Reasoning:** Automatically calculates relative dates (e.g., "tomorrow", "next Monday") and appends the corresponding academic week (e.g., "Week 8").
- **Anti-Hallucination:** Strict prompt engineering ensures the AI does not invent fake deadlines.
- **Local Persistence:** Saves your organized schedule locally in a `saved_schedule.json` file, so your data is not lost when you close the app.

---

##  How to Run the Application Locally

Since this is a local prototype, you need to set it up on your own computer. Please follow these steps carefully:

### Prerequisites
1. **Python 3.10+** installed on your system.
2. **Ollama** installed (Required if you want to use the Local Engine).
3. **Zhipu API Key** (Or other you prefer)(Required if you want to use the Cloud Engine).

### Step 1: Install Dependencies
Open your terminal (e.g., VS Code terminal or Command Prompt) in the project directory and run:
pip install streamlit ollama openai pypdf pillow python-dotenv

### Step 2: Choose Your Usage Mode
You can switch between these two modes at any time using the **"Engine Settings"** in the left sidebar of the app. **You only need to set up the mode you want to use.** 

#### Mode A: Use the Cloud Engine only (Easy & Fast)
*Recommended for users who don't want to download large local models.*
1. Register at [Zhipu Open Platform](https://open.bigmodel.cn/) and get a free API Key.(Or other model you prefer)
2. Create a file named `.env` in the root directory of this project.
3. Add your API key to the `.env` file:
   ZHIPU_API_KEY=your_api_key_here
4. *Note: You can skip Mode B entirely. Just select "GLM Cloud API" in the app sidebar.*

#### Mode B: Use the Local Engine (Private & Offline)
*Recommended for users who want maximum privacy and have Ollama installed.*
1. Ensure Ollama is running in the background (check for the llama icon in your system tray).
2. Download the required models by running these commands in your terminal:
   ollama pull qwen3-vl:4b
   ollama pull qwen2.5:3b
3. *Note: If you don't want to use the cloud, you don't need to create the `.env` file. Just select "Local Ollama" in the app sidebar.*

### Step 3: Launch the App
In your terminal, run the following command:
python -m streamlit run demo.py

Your default web browser should automatically open the application at http://localhost:8501.

---

## How to Use the Demo

1. **Select Engine:** On the left sidebar, choose between **Local Ollama** or **GLM Cloud API**.
2. **Choose Input Method:** Select whether you want to upload an image, a PDF, or paste raw text.
3. **Process:** Click the **🚀 Process** button.
4. **View Results:** The AI will extract the tasks, calculate the exact dates, and generate a structured table.
5. **Ask Questions:** Use the chat box at the bottom to ask questions about your schedule (e.g., "What do I have due in Week 9?").
6. **Clear Data:** Click **🗑️ Clear All Data** to start a fresh schedule.

---

## ⚙️ Customization: How to Change AI Models

Our code is designed to be highly modular. If you want to use a different or more powerful model, you can easily do so by editing the `demo.py` file.

### 1. Changing the Cloud Engine (API Models)
If you have an API key for a different provider (e.g., OpenAI, DeepSeek), you can swap the model.
Open `demo.py` and locate the `if "GLM" in engine_choice:` block.
Change the `model_to_use` variable to your desired model name:

# Example: Change from Zhipu GLM to OpenAI GPT-4o
client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY"), # Change your .env key name
    base_url="https://api.openai.com/v1" # Change the base URL
)
model_to_use = "gpt-4o-mini"  # Enter the model name here

### 2. Changing the Local Engine (Ollama Models)
If you have a more powerful computer and want to use a larger local model (e.g., Qwen 7B or Llama 3), first download it via your terminal:
ollama pull qwen2.5:7b

Then, open `demo.py` and locate the `else:` block (under the Local Engine section). Replace the `model_name`:

# For text processing:
model_name = 'qwen2.5:7b' # Replace 'qwen2.5:3b' with your downloaded model

# For image processing:
model_name = 'qwen3-vl:7b' # Replace 'qwen3-vl:4b' with your downloaded vision model

*Note: Larger models require significantly more RAM and GPU resources. If your computer becomes too slow, switch back to the 3B/4B versions.*

---