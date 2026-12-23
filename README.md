# Pheobe – NLP Desktop Assistant

Pheobe is a Python-based desktop assistant that combines **Natural Language Processing (NLP), voice interaction, and desktop automation**. It accepts spoken or typed commands, identifies the user's intent, extracts relevant details, and performs actions such as opening websites, finding files, managing Chrome profiles, controlling system settings, and navigating browser tabs and windows.

The project includes a Tkinter graphical interface, a speech-recognition and text-to-speech pipeline, a trained intent-classification model, and separate automation modules.

## Key Features

### 1. Browser and Web Automation
- Launch Google Chrome.
- Open supported websites, including YouTube, Google, Gmail, LinkedIn, GitHub, Facebook, Instagram, WhatsApp, Amazon, Flipkart, and ChatGPT.
- Search the web using Google.
- Open a website when a supported website name or domain is provided.

### 2. Chrome Profile Management
- Read Chrome profile information from Chrome's local `Local State` file.
- List detected profiles with Google account email addresses.
- Select a profile using a numbered option.
- Open Gmail using the selected Chrome profile.

> Account detection depends on the profile information available locally in Chrome. Profile selection opens a Chrome window for that profile; it does not switch the Google account inside an already-open Gmail tab.

### 3. File and Folder Search
- Open common folders such as Desktop, Documents, Downloads, Pictures, Music, and Videos.
- Open a drive by its drive letter, for example, `open D drive`.
- Search for files and folders by name.
- Recognize spoken file extensions and common file types, including PDF, Word, Excel, PowerPoint, text, images, video, audio, and Python files.
- Search user folders first and then available drives, with time limits and exclusions for common system and cache directories.

### 4. YouTube Music Search
- Extract a song title from a play command.
- Open YouTube search results for the requested song.

> Pheobe searches for a song and displays YouTube results; it does not directly control playback or guarantee that a particular result starts playing.

### 5. Sound, Brightness, and Screenshot
- Increase or decrease system volume in 5% steps by default.
- Increase or decrease display brightness in 10% steps by default.
- Capture a screenshot and save it as a timestamped PNG in the user's Pictures folder.

### 6. Tabs and Windows
- Switch to the next or previous tab.
- Open a new tab or window.
- Close the current tab.
- Switch between windows using `Alt + Tab`.

Keyboard shortcuts are sent to the currently focused application. When Pheobe's GUI is focused, it attempts to return to the previously active window before sending tab shortcuts.

### 7. Windows System Controls
- Lock the computer.
- Schedule shutdown or restart with a 10-second delay.
- Cancel a pending shutdown or restart.
- Exit the assistant.

**Caution:** Shutdown and restart commands affect the computer. Use them carefully.

### 8. Graphical User Interface
The Tkinter interface provides:
- A chat-style command and response area.
- Display of the predicted NLP intent and confidence.
- Microphone input and typed command entry.
- Quick-action buttons.
- A refreshable, clickable Chrome account list.
- A voice-reply mute option.
- A hands-free listening option, enabled by default.

## Technology Stack

| Area | Technologies |
|---|---|
| Programming language | Python |
| GUI | Tkinter |
| NLP feature extraction | TF-IDF |
| Intent classification | Scikit-learn Logistic Regression |
| Model persistence | Joblib |
| Speech-to-text | SpeechRecognition, Google Speech Recognition service |
| Text-to-speech | pyttsx3 |
| Browser automation | Python `webbrowser`, Chrome profile files |
| System automation | Windows APIs, PowerShell |
| Audio control | Pycaw, Comtypes |
| Brightness control | screen-brightness-control, Windows WMI fallback |
| Data handling | Pandas, NumPy |
| Evaluation and visualization | Scikit-learn, Matplotlib |
| Screenshot capture | Pillow |

## Project Structure

```text
Pheobe_NLP_Desktop_Assistant/
│
├── app.py
├── gui.py
├── config.py
├── requirements.txt
├── README.md
├── .gitignore
│
├── automation/
│   ├── __init__.py
│   ├── browser.py
│   ├── commands.py
│   ├── files.py
│   ├── music.py
│   └── system.py
│
├── data/
│   ├── intents.csv
│   └── README.md
│
├── evaluation/
│   ├── __init__.py
│   ├── README.md
│   └── results/
│       ├── metrics.txt
│       ├── confusion_matrix.png
│       └── .gitkeep
│
├── nlp/
│   ├── __init__.py
│   ├── entity_extractor.py
│   ├── intent_classifier.py
│   ├── intent_model.joblib
│   └── preprocessing.py
│
├── screenshots/
│   └── .gitkeep
│
├── speech/
│   ├── __init__.py
│   └── speech.py
│
└── training/
    ├── __init__.py
    ├── train_model.py
    └── evaluate_model.py
```

## Installation and Setup

### Prerequisites
- Windows 10 or Windows 11 is recommended because several system-control features use Windows APIs and PowerShell.
- Python 3.9 or later.
- Google Chrome installed for Chrome and profile-related features.
- A working microphone for voice commands.
- Internet access for Google speech recognition and opening online services.

### 1. Clone the Repository

```bash
git clone <your-repository-url>
cd Pheobe_NLP_Desktop_Assistant
```

Alternatively, download and extract the project ZIP, then open the project folder in a terminal.

### 2. Create a Virtual Environment

```bash
python -m venv venv
```

Activate it in Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, you can use Command Prompt:

```cmd
venv\Scripts\activate
```

### 3. Install Dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

**Note:** PyAudio and some Windows audio dependencies can require a compatible wheel or additional setup depending on the Python version and system. If installation fails, resolve that dependency before starting voice input.

### 4. Run the Application

To launch the graphical interface:

```bash
python gui.py
```

The GUI starts hands-free listening by default. You can also type commands in the input box or use the quick-action buttons.

To run the command-line voice assistant, use:

```bash
python app.py
```

## Example Commands

| Operation | Example command |
|---|---|
| Open Chrome | `open chrome` |
| Open a website | `open youtube` |
| Open Gmail | `open gmail` |
| Search the web | `search python tutorials` |
| List Chrome accounts | `show my accounts` |
| Select an account | `option 2` |
| Open a file | `open my resume` |
| Open a folder | `open study materials folder` |
| Open a drive | `open D drive` |
| Find an Excel file | `open excel file budget` |
| Search for a song | `play shape of you` |
| Increase volume | `volume up` |
| Decrease volume | `volume down` |
| Increase brightness | `increase the brightness` |
| Decrease brightness | `dim the screen` |
| Take a screenshot | `take a screenshot` |
| Next tab | `next tab` |
| Previous tab | `previous tab` |
| New tab | `new tab` |
| New window | `new window` |
| Close tab | `close tab` |
| Switch window | `switch window` |
| Lock computer | `lock computer` |
| Shut down | `shutdown` |
| Restart | `restart computer` |
| Cancel shutdown | `cancel shutdown` |
| Exit Pheobe | `goodbye` |

The exact phrasing accepted depends on the intent dataset and the command/entity handling rules.

## NLP Model

Pheobe uses a supervised text-classification pipeline:

1. **Dataset:** `data/intents.csv` contains natural-language command examples and their corresponding intent labels.
2. **Preprocessing:** `nlp/preprocessing.py` lowercases and normalizes command text.
3. **Feature extraction:** `TfidfVectorizer` converts text into numerical features using unigrams and bigrams.
4. **Classification:** Logistic Regression predicts the command intent.
5. **Model saving:** Joblib saves the trained pipeline to `nlp/intent_model.joblib`.
6. **Entity extraction:** `nlp/entity_extractor.py` extracts details such as account option numbers, file or folder names, song names, brightness direction, and keyboard shortcut intent.
7. **Action execution:** `automation/commands.py` maps recognized intents to the relevant automation functions.

The included dataset has **308 command examples across 25 intent categories**.

### Train the Model

From the project root:

```bash
python training/train_model.py
```

This reads `data/intents.csv` and updates:

```text
nlp/intent_model.joblib
```

### Evaluate the Model

```bash
python training/evaluate_model.py
```

The evaluation script writes the classification metrics and confusion matrix to:

```text
evaluation/results/
├── metrics.txt
└── confusion_matrix.png
```

**Evaluation note:** The currently included evaluation script loads the saved model after creating a train/test split, rather than training a fresh model only on the training split. Since the saved model was trained on the complete dataset, the stored test metrics may be optimistic and should not be presented as an independent holdout result. For a rigorous evaluation, train the model inside the evaluation script using only the training partition, then evaluate on the untouched test partition.

## Configuration

Adjust application settings in `config.py`:

- `LISTEN_TIMEOUT`: maximum wait for speech to begin.
- `PHRASE_TIME_LIMIT`: maximum duration of one recorded phrase.
- `CONFIDENCE_THRESHOLD`: minimum confidence used by the NLP command pipeline.
- `VOLUME_STEP`: volume change per command (default: 5).
- `BRIGHTNESS_STEP`: brightness change per command (default: 10).
- `SEARCH_URL`: Google search URL template.
- `YOUTUBE_SEARCH_URL`: YouTube search URL template.

## Important Notes and Limitations

- Voice recognition uses Google's online recognition service and requires an internet connection. Typed commands and GUI buttons can be used without speech recognition.
- Text-to-speech uses the locally installed `pyttsx3` engine.
- Brightness adjustment depends on display and driver support. Some external monitors do not expose software brightness controls.
- Chrome profile discovery reads local Chrome profile metadata. It does not retrieve passwords.
- File searching is time-limited and skips common system, cache, and dependency directories. A file may not be found if it is outside the scanned locations or the search time limit is reached.
- Tab and window shortcuts operate on the currently focused application, not exclusively on Chrome.
- The application is primarily designed for Windows; some automation functions rely specifically on Windows APIs.
- Keep the computer awake while using voice interaction and ensure microphone permission is enabled.

## Future Improvements

- Add a more rigorous train/test evaluation workflow and expand the command dataset.
- Add safer confirmation prompts for shutdown and restart.
- Improve handling of ambiguous file matches and provide a selectable search-results list.
- Add offline speech recognition as an optional mode.
- Add automated unit and integration tests for desktop actions.

## Author

**Navinchand Sahu**

---

*Pheobe – NLP Desktop Assistant | Python · NLP · Machine Learning · Desktop Automation*
