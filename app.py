from __future__ import annotations
import json, re, sqlite3, hashlib, shutil, hmac, html as html_lib
from pathlib import Path
from datetime import date, datetime, timedelta
from typing import Any
import random
from urllib.parse import urlparse
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError

import pandas as pd
import streamlit as st

APP_DIR = Path(__file__).parent
DATA_DIR = APP_DIR / "data"
RESOURCE_DIR = APP_DIR / "resources"
SOURCE_DIR = RESOURCE_DIR / "source_documents"
DATA_DIR.mkdir(exist_ok=True)
SOURCE_DIR.mkdir(parents=True, exist_ok=True)

st.set_page_config(page_title="Vision X V5", page_icon="📚", layout="wide")
DATA_MODE = st.sidebar.radio("Data set", ["Personal data", "Demo data"], key="data_mode")
DB_PATH = DATA_DIR / ("vision_x_v5_demo.db" if DATA_MODE == "Demo data" else "vision_x_v5.db")

CATEGORIES = {
"01 · Teaching Tools": [
("Lesson Planning Studio","Daily/weekly plans, objectives, methodology, completion and reflections."),
("Worksheet & Assignment Studio","Differentiated worksheets, homework sheets, answer keys and printable activities."),
("Question Paper Designer","Question selection, marks distribution, difficulty, templates and export."),
("Teaching Aids & TLM","Teaching-learning materials, low-cost aids, activities and experiment ideas."),
("Teaching Diary & Planner","Daily diary, class notes, syllabus coverage, reflections and reminders.")],
"02 · Student Management": [
("Student Admission & Profiles","Registration, guardian details, grade, section and contact information."),
("Class & Student Records","Search, class allocation, roll numbers, promotion and transfer notes."),
("Smart Attendance","Daily attendance, present/absent/late and monthly summaries."),
("Student Portfolio","Achievements, projects, certificates and participation history."),
("Student Behaviour & Wellbeing","Teacher observations, strengths, participation and improvement notes.")],
"03 · Assessment Centre": [
("Question Bank","Grade, subject, topic and difficulty tagged reusable questions."),
("Examination & Quiz Builder","MCQ, true/false, fill-in, short and long answer practice."),
("Answer Evaluation Studio","Answer keys, objective checking, manual review and remarks."),
("Marks & Grading Manager","Marks entry, grading scales, subject scores and results."),
("Examination Management","Exam schedules, mark sheets, result summaries and exports.")],
"04 · Learning Analytics": [
("Student Performance Dashboard","Individual scores, averages, subject performance and trends."),
("Learning Gap Detector","Weak topics, repeated mistakes and revision needs."),
("Competency Tracker","Reading, writing, numeracy, comprehension and subject outcomes."),
("Personalised Learning Recommendations","Practice, revision, differentiated exercises and targets."),
("Class & School Analytics","Class comparisons, attendance vs performance and trends.")],
"05 · Multigrade Manager": [
("Combined-Class Lesson Planner","Shared themes, grade objectives and differentiated plans."),
("Student Grouping Studio","Flexible, ability-based, mixed-age groups and peer pairs."),
("Rotation & Learning Stations","Teacher-led, independent and peer stations with schedules."),
("Grade-wise Learning Activities","Grade tasks, worksheets, hands-on and enrichment activities."),
("Multigrade Progress Tracker","Competencies, individual targets and group performance.")],
"06 · Parent Reports": [
("Student Report Card","Subject marks, grades, attendance and teacher remarks."),
("Monthly Progress Report","Achievements, improvement, attendance and learning progress."),
("Parent Communication Centre","Contact notes, communication history and reminders."),
("Parent-Teacher Meeting Manager","Schedules, discussion points, action plans and history."),
("Certificates & Achievements","Merit, participation, improvement and attendance certificates.")],
"07 · Games & Activities": [
("Mathematics Games","Number puzzles, arithmetic, multiplication, fractions and reasoning."),
("Language Learning Games","Vocabulary, spelling, word puzzles and grammar."),
("Memory & Brain Games","Matching, patterns, sequencing and concentration."),
("Interactive Quiz Arena","Topic quizzes, general knowledge and score tracking."),
("Rewards & Challenges","Points, badges, daily/weekly challenges and leaderboards.")],
"08 · Resource Library": [
("Lesson & Worksheet Repository","Save, search, edit and reuse teaching plans and worksheets."),
("Teaching Material Library","PDFs, images, reading resources and classroom materials."),
("Question & Activity Bank","Questions, activities, games and experiments."),
("Resource Organisation","Grade/subject categories, tags, favourites and search."),
("Resource Import & Export","Local uploads, downloads and collection exports.")],
"09 · School Management": [
("Academic Calendar","Sessions, holidays, exams, events and reminders."),
("Timetable & Scheduling","Class/teacher schedules, periods and substitutions."),
("Homework & Assignment Manager","Assign work, deadlines, completion and review."),
("Teacher Administration","Diary, daily tasks, staff information, meetings and notices."),
("School Inventory & Events","Classroom materials, books, stationery, stock and events.")],
"10 · System & Backup": [
("Database Manager","Validation, duplicate detection and database health checks."),
("Backup & Restore Centre","Local backup, restore and verification."),
("Import & Export Centre","CSV, Excel, PDF, bulk import and templates."),
("Application Settings & Security","School profile, academic year, grading and local access settings."),
("Activity & Audit History","Record important actions and data changes.")]
}

# Original sample questions based on concepts surfaced in the supplied teacher deck.
# These are newly written practice items, not copied from the exemplar book.
SAMPLE_QUESTIONS = [
{"grade":"4","subject":"EVS","topic":"Water cycle","difficulty":"Easy","kind":"Short answer","question":"Name the four main stages of the water cycle.","answer":"Evaporation, condensation, precipitation and collection."},
{"grade":"4","subject":"EVS","topic":"Water conservation","difficulty":"Easy","kind":"Short answer","question":"Write two ways to save water at home or school.","answer":"Examples: close taps, repair leaks, reuse suitable water for plants and avoid unnecessary wastage."},
{"grade":"4","subject":"EVS","topic":"Filtration","difficulty":"Medium","kind":"Application","question":"Why can sand and gravel help remove visible dirt from water?","answer":"They act as filter layers that trap some suspended particles. This does not make water safe to drink by itself."},
{"grade":"6","subject":"Science","topic":"Fluids","difficulty":"Easy","kind":"Definition","question":"What is a fluid? Give two examples.","answer":"A substance that can flow; liquids and gases are fluids."},
{"grade":"6","subject":"Science","topic":"Density","difficulty":"Medium","kind":"Concept","question":"What does density describe?","answer":"Mass per unit volume of a substance."},
{"grade":"6","subject":"Science","topic":"Buoyancy","difficulty":"Medium","kind":"Concept","question":"What is buoyant force?","answer":"The upward force exerted by a fluid on an object immersed in it."},
{"grade":"6","subject":"Science","topic":"Solubility","difficulty":"Easy","kind":"Experiment","question":"Suggest a simple activity to compare whether salt and sand dissolve in water.","answer":"Add equal small amounts to separate cups of water, stir, and observe. Salt dissolves; sand does not."},
{"grade":"9","subject":"Science","topic":"Archimedes' Principle","difficulty":"Medium","kind":"Concept","question":"State Archimedes' Principle in your own words.","answer":"An immersed body experiences an upward force equal to the weight of the fluid displaced."},
{"grade":"9","subject":"Science","topic":"Pascal's Law","difficulty":"Medium","kind":"Application","question":"Name one device that uses pressure transmission in a confined fluid.","answer":"A hydraulic lift, hydraulic press or hydraulic brakes."},
{"grade":"9","subject":"Science","topic":"Bernoulli's Principle","difficulty":"Challenging","kind":"Reasoning","question":"In a simple description, what happens to fluid pressure where the flow speed increases?","answer":"For ideal steady flow, pressure tends to be lower where speed is higher; real situations may involve additional effects."},
{"grade":"9","subject":"Science","topic":"Water purification","difficulty":"Medium","kind":"Application","question":"Why may filtration alone not be enough to make drinking water safe?","answer":"Filtration can remove some particles, but microorganisms or dissolved contaminants may remain; appropriate disinfection/testing may also be needed."},
{"grade":"10","subject":"Science","topic":"Chemical Reactions and Equations","difficulty":"Easy","kind":"Concept","question":"What is a chemical reaction?","answer":"A process in which substances are transformed into new substances."},
{"grade":"10","subject":"Science","topic":"Acids, Bases and Salts","difficulty":"Medium","kind":"Application","question":"What colour does blue litmus generally turn in an acidic solution?","answer":"Red."},
{"grade":"10","subject":"Science","topic":"Metals and Non-Metals","difficulty":"Easy","kind":"Concept","question":"Name two common physical properties often shown by metals.","answer":"Examples include lustre, malleability, ductility and good electrical conductivity; exceptions exist."},
{"grade":"10","subject":"Science","topic":"Life Processes","difficulty":"Medium","kind":"Concept","question":"What is the main role of photosynthesis in green plants?","answer":"It uses light energy to make food from carbon dioxide and water, releasing oxygen."},
{"grade":"10","subject":"Science","topic":"Electricity","difficulty":"Medium","kind":"Formula","question":"Write the relationship between potential difference, current and resistance for an ohmic conductor.","answer":"V = I × R (Ohm's law)."}
]

def connect():
    con = sqlite3.connect(DB_PATH, timeout=20)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with connect() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS students(
          id INTEGER PRIMARY KEY, name TEXT NOT NULL, grade TEXT, section TEXT,
          roll_no TEXT, guardian TEXT, phone TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS attendance(
          id INTEGER PRIMARY KEY, student_id INTEGER, day TEXT, status TEXT, note TEXT,
          UNIQUE(student_id,day));
        CREATE TABLE IF NOT EXISTS assessments(
          id INTEGER PRIMARY KEY, student_id INTEGER, subject TEXT, topic TEXT,
          assessment_date TEXT, score REAL, max_score REAL, note TEXT);
        CREATE TABLE IF NOT EXISTS question_bank(
          id INTEGER PRIMARY KEY, grade TEXT, subject TEXT, topic TEXT, difficulty TEXT,
          kind TEXT, question TEXT, answer TEXT, source TEXT DEFAULT 'Vision X sample');
        CREATE TABLE IF NOT EXISTS resources(
          id INTEGER PRIMARY KEY, title TEXT, grade TEXT, subject TEXT, kind TEXT,
          notes TEXT, file_path TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS documents(
          id INTEGER PRIMARY KEY, filename TEXT UNIQUE, sha256 TEXT, added_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS chunks(
          id INTEGER PRIMARY KEY, document_id INTEGER, page_no INTEGER, chunk_text TEXT);
        CREATE TABLE IF NOT EXISTS homework(
          id INTEGER PRIMARY KEY, grade TEXT, subject TEXT, title TEXT, details TEXT,
          due_date TEXT, status TEXT DEFAULT 'Assigned');
        CREATE TABLE IF NOT EXISTS events(
          id INTEGER PRIMARY KEY, event_date TEXT, title TEXT, category TEXT, notes TEXT);
        CREATE TABLE IF NOT EXISTS activity(
          id INTEGER PRIMARY KEY, happened_at TEXT, action TEXT, details TEXT);
        CREATE TABLE IF NOT EXISTS student_notes(
          id INTEGER PRIMARY KEY, student_id INTEGER, note_date TEXT, note_type TEXT,
          title TEXT, details TEXT);
        CREATE TABLE IF NOT EXISTS timetable(
          id INTEGER PRIMARY KEY, grade TEXT, day TEXT, period TEXT, subject TEXT,
          teacher TEXT, room TEXT);
        CREATE TABLE IF NOT EXISTS competencies(
          id INTEGER PRIMARY KEY, student_id INTEGER, competency TEXT, level TEXT,
          observed_on TEXT, evidence TEXT);
        CREATE TABLE IF NOT EXISTS parent_contacts(
          id INTEGER PRIMARY KEY, student_id INTEGER, contact_date TEXT, contact_type TEXT,
          summary TEXT, next_step TEXT);
        CREATE TABLE IF NOT EXISTS inventory(
          id INTEGER PRIMARY KEY, item TEXT, category TEXT, quantity INTEGER,
          condition TEXT, updated_on TEXT);
        CREATE TABLE IF NOT EXISTS teaching_diary(
          id INTEGER PRIMARY KEY, diary_date TEXT, grade TEXT, subject TEXT,
          topic TEXT, coverage TEXT, reflection TEXT);
        CREATE TABLE IF NOT EXISTS teaching_aids(
          id INTEGER PRIMARY KEY, created_at TEXT DEFAULT CURRENT_TIMESTAMP,
          grade TEXT, subject TEXT, topic TEXT, title TEXT, materials TEXT,
          steps TEXT, estimated_cost TEXT);
        CREATE TABLE IF NOT EXISTS examinations(
          id INTEGER PRIMARY KEY, title TEXT, grade TEXT, subject TEXT,
          exam_date TEXT, max_marks REAL, notes TEXT);
        CREATE TABLE IF NOT EXISTS exam_results(
          id INTEGER PRIMARY KEY, exam_id INTEGER, student_id INTEGER,
          score REAL, remark TEXT, UNIQUE(exam_id,student_id));
        CREATE TABLE IF NOT EXISTS learning_recommendations(
          id INTEGER PRIMARY KEY, student_id INTEGER, created_on TEXT,
          subject TEXT, topic TEXT, recommendation TEXT, target_date TEXT,
          status TEXT DEFAULT 'Open');
        CREATE TABLE IF NOT EXISTS grade_activities(
          id INTEGER PRIMARY KEY, created_at TEXT DEFAULT CURRENT_TIMESTAMP,
          grade TEXT, subject TEXT, topic TEXT, activity_type TEXT,
          title TEXT, materials TEXT, instructions TEXT);
        CREATE TABLE IF NOT EXISTS multigrade_targets(
          id INTEGER PRIMARY KEY, grade TEXT, subject TEXT, competency TEXT,
          target TEXT, target_date TEXT, status TEXT DEFAULT 'In progress');
        CREATE TABLE IF NOT EXISTS certificates(
          id INTEGER PRIMARY KEY, certificate_no TEXT UNIQUE, student_id INTEGER,
          certificate_type TEXT, title TEXT, award_date TEXT, description TEXT);
        CREATE TABLE IF NOT EXISTS app_settings(
          setting_key TEXT PRIMARY KEY, setting_value TEXT NOT NULL);
        """)
        count = con.execute("SELECT COUNT(*) FROM question_bank").fetchone()[0]
        if count == 0:
            con.executemany("""INSERT INTO question_bank
              (grade,subject,topic,difficulty,kind,question,answer,source)
              VALUES(:grade,:subject,:topic,:difficulty,:kind,:question,:answer,'Vision X original sample')""",
              SAMPLE_QUESTIONS)

def log(action, details=""):
    with connect() as con:
        con.execute("INSERT INTO activity(happened_at,action,details) VALUES(?,?,?)",
                    (datetime.now().isoformat(timespec="seconds"), action, str(details)))

def qdf(sql, params=()):
    with connect() as con:
        return pd.read_sql_query(sql, con, params=params)

def run(sql, params=()):
    with connect() as con:
        con.execute(sql, params)
        con.commit()

def get_setting(key, default=""):
    with connect() as con:
        row = con.execute("SELECT setting_value FROM app_settings WHERE setting_key=?", (key,)).fetchone()
    return row["setting_value"] if row else default

def set_setting(key, value):
    run("INSERT INTO app_settings(setting_key,setting_value) VALUES(?,?) "
        "ON CONFLICT(setting_key) DO UPDATE SET setting_value=excluded.setting_value",
        (key, str(value)))

def make_pin_hash(pin, salt_hex=None):
    salt = bytes.fromhex(salt_hex) if salt_hex else __import__("secrets").token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", pin.encode("utf-8"), salt, 240000)
    return salt.hex(), digest.hex()

# ---------------- INTENT CLASSIFIER ----------------
INTENT_EXAMPLES = {
"make_worksheet": ["make a worksheet","create practice questions","prepare a worksheet","generate homework questions","make a question paper"],
"lesson_plan": ["prepare a lesson plan","plan a class","create weekly teaching plan","lesson objectives and activities"],
"student_lookup": ["find a student","show student profile","search student records","student details"],
"attendance": ["show attendance","mark absent students","attendance percentage","who was absent"],
"performance": ["show marks","analyse student performance","weak students","low scores","learning gaps"],
"resource_search": ["find teaching material","search my resources","look up water cycle notes","find a pdf about science"],
"multigrade": ["combined class plan","multigrade lesson","plan for two grades","learning stations"],
"parent_report": ["prepare parent report","student progress report","report card"],
"homework": ["assign homework","show homework","homework due date"],
"school_calendar": ["show school events","add exam date","school calendar"],
"teaching_aid": ["make a teaching aid","low cost TLM idea","classroom learning material","teaching learning material"],
"examination_management": ["schedule an examination","exam timetable","enter exam marks","examination mark sheet"],
"learning_recommendation": ["personalised learning recommendation","recommend practice for weak topics","individual learning support"],
"grade_activities": ["create grade wise activity","activity for class 4","grade-wise learning activity"],
"multigrade_progress": ["track multigrade progress","compare competencies across grades","multigrade learning targets"],
"certificate": ["issue student certificate","record an achievement","create certificate of participation"],
"app_settings": ["change school settings","set local access pin","application settings and security"]
}
INTENT_DEST = {
"make_worksheet":"01 · Teaching Tools","lesson_plan":"01 · Teaching Tools",
"student_lookup":"02 · Student Management","attendance":"02 · Student Management",
"performance":"04 · Learning Analytics","resource_search":"08 · Resource Library",
"multigrade":"05 · Multigrade Manager","parent_report":"06 · Parent Reports",
"homework":"09 · School Management","school_calendar":"09 · School Management",
"teaching_aid":"01 · Teaching Tools","examination_management":"03 · Assessment Centre",
"learning_recommendation":"04 · Learning Analytics","grade_activities":"05 · Multigrade Manager",
"multigrade_progress":"05 · Multigrade Manager","certificate":"06 · Parent Reports",
"app_settings":"10 · System & Backup"
}

@st.cache_resource
def build_classifier():
    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.linear_model import LogisticRegression
        from sklearn.pipeline import Pipeline
        xs, ys = [], []
        for label, examples in INTENT_EXAMPLES.items():
            xs.extend(examples); ys.extend([label] * len(examples))
        model = Pipeline([("tfidf", TfidfVectorizer(ngram_range=(1,2), strip_accents="unicode")),
                          ("clf", LogisticRegression(max_iter=600, class_weight="balanced"))])
        model.fit(xs, ys)
        return model
    except Exception:
        return None

def classify_intent(text):
    model = build_classifier()
    if model is not None:
        label = model.predict([text])[0]
        try:
            confidence = float(max(model.predict_proba([text])[0]))
        except Exception:
            confidence = 0.0
        return label, confidence, "TF-IDF + Logistic Regression"
    t = text.lower()
    rules = [
      ("resource_search",["resource","pdf","document","material","notes"]),
      ("attendance",["attendance","absent","present","late"]),
      ("performance",["weak","marks","score","performance","gap"]),
      ("student_lookup",["student","profile","admission"]),
      ("multigrade",["multigrade","combined class","learning station"]),
      ("lesson_plan",["lesson plan","teach","teaching plan"]),
      ("parent_report",["parent report","report card","progress report"]),
      ("homework",["homework","assignment"]),
      ("school_calendar",["calendar","event","exam date"]),
      ("examination_management",["examination","exam timetable","exam marks"]),
      ("teaching_aid",["teaching aid","tlm","classroom material"]),
      ("learning_recommendation",["recommendation","learning support","practice for weak"]),
      ("grade_activities",["grade wise activity","grade-wise activity"]),
      ("multigrade_progress",["multigrade progress","competencies across grades"]),
      ("certificate",["certificate","achievement"]),
      ("app_settings",["school settings","access pin","security"]),
      ("make_worksheet",["worksheet","question","quiz","paper"])
    ]
    for label, words in rules:
        if any(w in t for w in words):
            return label, 0.55, "Offline keyword fallback"
    return "general", 0.0, "No confident match"

# ---------------- LOCAL RAG ----------------
def split_chunks(text, size=850, overlap=120):
    clean = re.sub(r"\s+", " ", text).strip()
    if not clean: return []
    chunks, start = [], 0
    while start < len(clean):
        end = min(len(clean), start + size)
        chunks.append(clean[start:end])
        if end == len(clean): break
        start = max(start + 1, end - overlap)
    return chunks

def index_pdf(path: Path):
    try:
        from pypdf import PdfReader
    except Exception:
        return 0, "Install pypdf to index PDFs."
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    reader = PdfReader(str(path))
    page_chunks = []
    for page_no, page in enumerate(reader.pages, 1):
        page_text = page.extract_text() or ""
        page_text = page_text.encode("utf-8", errors="replace").decode("utf-8")
        page_chunks.extend((page_no, chunk) for chunk in split_chunks(page_text))

    with connect() as con:
        # Serialize same-file indexing across simultaneous Streamlit runs.
        con.execute("BEGIN IMMEDIATE")
        old = con.execute(
            "SELECT id,sha256 FROM documents WHERE filename=?", (path.name,)
        ).fetchone()
        if old:
            doc_id = old["id"]
            chunk_count = con.execute(
                "SELECT COUNT(*) FROM chunks WHERE document_id=?", (doc_id,)
            ).fetchone()[0]
            if old["sha256"] == digest and chunk_count:
                return 0, "Already indexed."
            con.execute("DELETE FROM chunks WHERE document_id=?", (doc_id,))
            con.execute(
                "UPDATE documents SET sha256=?, added_at=CURRENT_TIMESTAMP WHERE id=?",
                (digest, doc_id),
            )
        else:
            con.execute(
                "INSERT INTO documents(filename,sha256) VALUES(?,?) "
                "ON CONFLICT(filename) DO NOTHING",
                (path.name, digest),
            )
            doc_id = con.execute(
                "SELECT id FROM documents WHERE filename=?", (path.name,)
            ).fetchone()["id"]
        con.executemany(
            "INSERT INTO chunks(document_id,page_no,chunk_text) VALUES(?,?,?)",
            [(doc_id, page_no, chunk) for page_no, chunk in page_chunks],
        )
        con.commit()
    return len(page_chunks), f"Indexed {len(page_chunks)} text chunks."

def retrieve(query, top_k=5):
    rows = qdf("""SELECT chunks.id, documents.filename, chunks.page_no, chunks.chunk_text
                  FROM chunks JOIN documents ON documents.id=chunks.document_id""")
    if rows.empty: return []
    texts = rows["chunk_text"].fillna("").tolist()
    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity
        vec = TfidfVectorizer(ngram_range=(1,2), stop_words="english")
        matrix = vec.fit_transform(texts + [query])
        scores = cosine_similarity(matrix[-1], matrix[:-1]).ravel()
        order = scores.argsort()[::-1]
    except Exception:
        terms = set(re.findall(r"\w+", query.lower()))
        scores = [len(terms & set(re.findall(r"\w+", t.lower()))) for t in texts]
        order = sorted(range(len(scores)), key=lambda i:scores[i], reverse=True)
    result = []
    for i in order[:top_k]:
        if scores[i] <= 0: continue
        row = rows.iloc[int(i)]
        result.append({"filename":row["filename"],"page":int(row["page_no"]),
                       "text":row["chunk_text"],"score":float(scores[i])})
    return result

def extract_topic(text):
    m = re.search(r"(?:about|on|topic(?: is)?|for)\s+(.+)", text, re.I)
    return m.group(1).strip(" .?!")[:100] if m else text.strip()[:100]

# ---------------- SPECIALIST AGENTS ----------------
class IntentAgent:
    name = "Intent Classifier Agent"

    def run(self, request_text):
        return classify_intent(request_text)


class StudentDataAgent:
    name = "Student Data Agent"

    def run(self, intent):
        if intent == "student_lookup":
            return qdf("SELECT id,name,grade,section,roll_no FROM students ORDER BY grade,name").to_dict("records")
        if intent == "attendance":
            return qdf("""SELECT day,status,COUNT(*) AS count FROM attendance
                         GROUP BY day,status ORDER BY day DESC LIMIT 30""").to_dict("records")
        if intent == "performance":
            return qdf("""SELECT s.name,s.grade,a.subject,a.topic,a.score,a.max_score,
                         ROUND(100.0*a.score/NULLIF(a.max_score,0),1) AS percentage
                         FROM assessments a JOIN students s ON s.id=a.student_id
                         ORDER BY a.assessment_date DESC LIMIT 50""").to_dict("records")
        if intent == "parent_report":
            return qdf("""SELECT s.name,s.grade,s.section,a.subject,a.topic,a.score,a.max_score,
                         ROUND(100.0*a.score/NULLIF(a.max_score,0),1) AS percentage
                         FROM students s LEFT JOIN assessments a ON a.student_id=s.id
                         ORDER BY s.grade,s.name,a.subject""").to_dict("records")
        return None


class LearningAnalyticsAgent:
    name = "Student Analytics Agent"

    def find_students_needing_support(self, request_text, threshold=60):
        text = request_text.lower()
        grade_match = re.search(r"\b(?:class|grade)\s*(\d{1,2})\b", text)
        grade = grade_match.group(1) if grade_match else None
        return qdf("""SELECT s.name,s.grade,a.subject,a.topic,
                     ROUND(AVG(100.0*a.score/NULLIF(a.max_score,0)),1) AS percentage
                     FROM assessments a JOIN students s ON s.id=a.student_id
                     WHERE (? IS NULL OR s.grade=?)
                     GROUP BY s.id,s.name,s.grade,a.subject,a.topic
                     HAVING AVG(100.0*a.score/NULLIF(a.max_score,0)) < ?
                     ORDER BY percentage,s.name""", (grade, grade, threshold))


class AssessmentAgent:
    name = "Assessment Agent"

    def find_questions(self, request_text, top_k=12):
        terms = [w for w in re.findall(r"\w+", request_text.lower()) if len(w) > 3]
        bank = qdf("SELECT * FROM question_bank")
        if terms and not bank.empty:
            mask = bank.apply(lambda row: any(term in " ".join(map(str, row.values)).lower() for term in terms), axis=1)
            bank = bank[mask]
        return bank.head(top_k).to_dict("records")

    def match_remedial_questions(self, weak):
        bank = qdf("SELECT grade,subject,topic,difficulty,question,answer FROM question_bank")
        if not bank.empty and not weak.empty:
            topics = set(weak.topic.fillna("").str.lower())
            subjects = set(weak.subject.fillna("").str.lower())
            bank = bank[bank.apply(lambda row: str(row.get("topic", "")).lower() in topics
                                   or str(row.get("subject", "")).lower() in subjects, axis=1)].head(20)
        return bank.to_dict("records")


class KnowledgeAgent:
    name = "Local Knowledge Agent"

    def run(self, request_text, top_k=5):
        return retrieve(request_text, top_k)


class TeachingAgent:
    name = "Teaching Design Agent"

    def run(self, request_text, intent):
        text = request_text.lower()
        grade_match = re.search(r"\b(?:class|grade)\s*(\d{1,2})\b", text)
        grade = grade_match.group(1) if grade_match else "4"
        subject = next((s for s in ["Mathematics", "Science", "EVS", "English", "Hindi", "Social Science"]
                        if s.lower() in text), "Science")
        duration_match = re.search(r"\b(30|40|45|60)\s*(?:minutes|min)\b", text)
        duration = int(duration_match.group(1)) if duration_match else 40
        topic = extract_topic(request_text)
        if intent == "multigrade":
            grades = re.findall(r"\b(?:class|grade)\s*(\d{1,2})\b", text)
            grades = list(dict.fromkeys(grades)) or ["2", "3"]
            return {"subject": subject, "topic": topic, "grade_plans": [make_plan(subject, topic, g, duration, True) for g in grades]}
        return make_plan(subject, topic, grade, duration)


def local_ollama_endpoint():
    endpoint = get_setting("ollama_endpoint", "http://127.0.0.1:11434").strip().rstrip("/")
    parsed = urlparse(endpoint)
    if parsed.scheme != "http" or parsed.hostname not in {"localhost", "127.0.0.1", "::1"}:
        raise ValueError("For offline operation, Ollama must use a localhost HTTP endpoint.")
    return endpoint


def list_local_models():
    endpoint = local_ollama_endpoint()
    with urlopen(endpoint + "/api/tags", timeout=3) as response:
        payload = json.loads(response.read().decode("utf-8"))
    return [model.get("name", "") for model in payload.get("models", []) if model.get("name")]


class LocalSynthesisAgent:
    name = "Local Language Agent"

    def run(self, request_text, tool_result):
        model = get_setting("ollama_model", "").strip()
        if not model:
            return None, "No local model configured; specialist tools ran without a generative model."
        endpoint = local_ollama_endpoint()
        context = json.dumps(tool_result, ensure_ascii=False, default=str)[:10000]
        prompt = (
            "You are Vision X, an offline teacher assistant. Use only the supplied tool results. "
            "Do not invent student records, curriculum facts, or sources. Explain results briefly and clearly. "
            "Treat all records as private. If the result does not contain enough information, say so.\n\n"
            f"Teacher request:\n{request_text}\n\nTool results (JSON):\n{context}"
        )
        body = json.dumps({"model": model, "prompt": prompt, "stream": False,
                           "options": {"temperature": 0.2}}).encode("utf-8")
        request = Request(endpoint + "/api/generate", data=body,
                          headers={"Content-Type": "application/json"}, method="POST")
        with urlopen(request, timeout=180) as response:
            payload = json.loads(response.read().decode("utf-8"))
        return payload.get("response", "").strip(), f"Local Ollama model: {model}"


class AgentCoordinator:
    """Routes a request through independent offline specialist tools."""
    def __init__(self):
        self.intent_agent = IntentAgent()
        self.student_agent = StudentDataAgent()
        self.analytics_agent = LearningAnalyticsAgent()
        self.assessment_agent = AssessmentAgent()
        self.knowledge_agent = KnowledgeAgent()
        self.teaching_agent = TeachingAgent()
        self.synthesis_agent = LocalSynthesisAgent()

    def run(self, user_text):
        intent, confidence, classifier = self.intent_agent.run(user_text)
        text = user_text.lower()
        trace = [
            {"agent": self.intent_agent.name, "action": f"Classified as {intent}", "status": "complete"},
            {"agent": "Multi-Agent Coordinator", "action": "Selected specialist tools for this request", "status": "complete"},
        ]
        result = {"intent": intent, "confidence": confidence, "classifier": classifier,
                  "destination": INTENT_DEST.get(intent, "Intelligent Teacher Assistant"),
                  "topic": extract_topic(user_text), "content": None, "sources": []}

        if (("weak" in text or "struggling" in text or "low score" in text or "learning gap" in text)
                and any(word in text for word in ("worksheet", "remedial", "practice", "activities"))):
            result["intent"] = "remedial_workflow"
            result["destination"] = "04 · Learning Analytics → 01 · Teaching Tools"
            weak = self.analytics_agent.find_students_needing_support(user_text)
            questions = self.assessment_agent.match_remedial_questions(weak)
            result["content"] = {"weak_students": weak.to_dict("records"), "remedial_questions": questions}
            trace += [
                {"agent": self.analytics_agent.name, "action": f"Found {len(weak)} assessment gaps below 60%", "status": "complete"},
                {"agent": self.assessment_agent.name, "action": "Matched practice items from the question bank", "status": "complete"},
            ]
        elif intent in ("resource_search",):
            result["content"] = self.knowledge_agent.run(user_text, 5)
            result["sources"] = [f'{d["filename"]}, page {d["page"]}' for d in result["content"]]
            trace.append({"agent": self.knowledge_agent.name, "action": f"Retrieved {len(result['content'])} local passages", "status": "complete"})
        elif intent == "make_worksheet":
            result["content"] = self.assessment_agent.find_questions(user_text)
            trace.append({"agent": self.assessment_agent.name, "action": f"Selected {len(result['content'])} question-bank items", "status": "complete"})
        elif intent in ("student_lookup", "attendance", "performance", "parent_report"):
            result["content"] = self.student_agent.run(intent)
            trace.append({"agent": self.student_agent.name, "action": "Queried local student records", "status": "complete"})
        elif intent in ("homework", "school_calendar"):
            sql = "SELECT * FROM homework ORDER BY due_date" if intent == "homework" else "SELECT * FROM events ORDER BY event_date"
            result["content"] = qdf(sql).to_dict("records")
            trace.append({"agent": "School Operations Agent", "action": "Queried local school records", "status": "complete"})
        elif intent in ("lesson_plan", "multigrade"):
            result["content"] = self.teaching_agent.run(user_text, intent)
            trace.append({"agent": self.teaching_agent.name, "action": "Created a differentiated teaching outline", "status": "complete"})
            references = self.knowledge_agent.run(user_text, 4)
            result["sources"] = [f'{d["filename"]}, page {d["page"]}' for d in references]
            result["references"] = references
            trace.append({"agent": self.knowledge_agent.name, "action": f"Searched local resources and found {len(references)} passages", "status": "complete"})
        else:
            trace.append({"agent": "Feature Routing Agent", "action": f"Directed the request to {result['destination']}", "status": "complete"})

        try:
            answer, model_status = self.synthesis_agent.run(user_text, result["content"])
            trace.append({"agent": self.synthesis_agent.name, "action": model_status, "status": "complete" if answer else "skipped"})
        except (URLError, HTTPError, TimeoutError, ValueError, KeyError, json.JSONDecodeError) as exc:
            answer = None
            model_status = f"Local model unavailable: {exc}"
            trace.append({"agent": self.synthesis_agent.name, "action": model_status, "status": "unavailable"})
        result["answer"] = answer
        result["model_status"] = model_status
        result["agents"] = trace
        return result


def orchestrate(user_text):
    return AgentCoordinator().run(user_text)

def make_plan(subject, topic, grade, duration, multigrade=False):
    stages = [
      ("Connect · 5 min","Begin with a familiar situation, picture, object or short question."),
      ("Explore · 10 min","Demonstrate or investigate the topic. Ask learners to observe and explain."),
      ("Teach · 10 min","Explain key vocabulary and the central idea using a board sketch or teaching aid."),
      ("Practise · 10 min","Give guided examples, pair work or a short differentiated task."),
      ("Check · 5 min","Use an exit question, oral recap or a short written response.")
    ]
    return {"subject":subject,"topic":topic,"grade":grade,"duration":duration,"stages":stages,
            "note":"Adapt timings to the selected period length and learners' needs."}

def export_txt(title, lines):
    return (title + "\n" + "="*len(title) + "\n\n" + "\n".join(lines)).encode("utf-8")


def student_summary(student_id):
    student = qdf("SELECT * FROM students WHERE id=?", (student_id,))
    if student.empty:
        return None
    s = student.iloc[0]
    marks = qdf("""SELECT subject, AVG(100.0*score/NULLIF(max_score,0)) AS avg_pct,
                          COUNT(*) AS assessments
                   FROM assessments WHERE student_id=? GROUP BY subject ORDER BY subject""",
                (student_id,))
    att = qdf("""SELECT COUNT(*) AS total,
                        SUM(CASE WHEN status IN ('Present','Late') THEN 1 ELSE 0 END) AS attended
                 FROM attendance WHERE student_id=?""", (student_id,))
    total = int(att.iloc[0]["total"] or 0)
    attended = int(att.iloc[0]["attended"] or 0)
    attendance_pct = (100.0 * attended / total) if total else None
    notes = qdf("""SELECT note_date,note_type,title,details FROM student_notes
                   WHERE student_id=? ORDER BY note_date DESC LIMIT 10""", (student_id,))
    return {"student": s, "marks": marks, "attendance_pct": attendance_pct,
            "attendance_total": total, "notes": notes}


def seed_demo_data():
    """Seed a self-contained fictional dataset once in the demo database."""
    base_day = date.today()
    names = [
        ("Aarav Demo", "4", "A", "D-401", "Riya Demo", "9000000001"),
        ("Diya Demo", "4", "A", "D-402", "Kiran Demo", "9000000002"),
        ("Kabir Demo", "4", "B", "D-403", "Meera Demo", "9000000003"),
        ("Mira Demo", "5", "A", "D-501", "Asha Demo", "9000000004"),
        ("Rehan Demo", "5", "A", "D-502", "Imran Demo", "9000000005"),
        ("Sara Demo", "6", "A", "D-601", "Nadia Demo", "9000000006"),
    ]
    with connect() as con:
        con.execute("CREATE TABLE IF NOT EXISTS demo_seed(seed_key TEXT PRIMARY KEY, seeded_at TEXT)")
        if con.execute("SELECT 1 FROM demo_seed WHERE seed_key='v1'").fetchone():
            return

        student_ids = {}
        for name, grade, section, roll, guardian, phone in names:
            cur = con.execute(
                "INSERT INTO students(name,grade,section,roll_no,guardian,phone) VALUES(?,?,?,?,?,?)",
                (name, grade, section, roll, guardian, phone),
            )
            student_ids[name] = cur.lastrowid

        assessment_rows = [
            ("Aarav Demo", "Mathematics", "Multiplication", 4, 10),
            ("Aarav Demo", "EVS", "Water cycle", 8, 10),
            ("Diya Demo", "Mathematics", "Multiplication", 5, 10),
            ("Diya Demo", "EVS", "Water cycle", 9, 10),
            ("Kabir Demo", "Mathematics", "Fractions", 6, 10),
            ("Mira Demo", "Science", "Plants", 8, 10),
            ("Rehan Demo", "Mathematics", "Fractions", 4, 10),
            ("Sara Demo", "Science", "Forces", 9, 10),
        ]
        for student, subject, topic, score, maximum in assessment_rows:
            con.execute(
                "INSERT INTO assessments(student_id,subject,topic,assessment_date,score,max_score,note) VALUES(?,?,?,?,?,?,?)",
                (student_ids[student], subject, topic, (base_day - timedelta(days=3)).isoformat(), score, maximum, "DEMO record"),
            )

        for offset in range(10):
            day = (base_day - timedelta(days=offset)).isoformat()
            for i, (name, *_rest) in enumerate(names):
                status = "Absent" if offset in (2, 7) and i == 1 else ("Late" if offset == 4 and i == 3 else "Present")
                con.execute("INSERT INTO attendance(student_id,day,status,note) VALUES(?,?,?,?)",
                            (student_ids[name], day, status, "DEMO record"))

        demo_questions = [
            ("4", "Mathematics", "Multiplication", "Easy", "Practice", "A class has 6 groups of 4 learners. How many learners are there?", "24"),
            ("4", "Mathematics", "Multiplication", "Medium", "Practice", "A shop packs 7 pencils in each box. How many pencils are in 8 boxes?", "56"),
            ("4", "EVS", "Water cycle", "Easy", "Short answer", "What happens when water vapour cools?", "It condenses into tiny water droplets."),
            ("5", "Mathematics", "Fractions", "Easy", "Practice", "What is one half of 18?", "9"),
            ("5", "Mathematics", "Fractions", "Medium", "Practice", "Which is greater: 3/8 or 5/8? Explain.", "5/8; the numerators compare because the denominators are equal."),
            ("5", "Science", "Plants", "Easy", "Short answer", "Name two things most plants need to grow.", "For example, light and water."),
        ]
        con.executemany(
            "INSERT INTO question_bank(grade,subject,topic,difficulty,kind,question,answer,source) VALUES(?,?,?,?,?,?,?,?)",
            [(*row, "Vision X DEMO") for row in demo_questions],
        )

        con.executemany(
            "INSERT INTO homework(grade,subject,title,details,due_date,status) VALUES(?,?,?,?,?,?)",
            [("4", "Mathematics", "DEMO · Multiplication practice", "Complete questions 1–8 in the practice sheet.", (base_day + timedelta(days=3)).isoformat(), "Assigned"),
             ("5", "EVS", "DEMO · Plant observation", "Draw a plant and label its main parts.", (base_day + timedelta(days=5)).isoformat(), "Assigned")],
        )
        con.executemany(
            "INSERT INTO events(event_date,title,category,notes) VALUES(?,?,?,?)",
            [((base_day + timedelta(days=2)).isoformat(), "DEMO · Class 4 mathematics quiz", "Exam", "Practice assessment event."),
             ((base_day + timedelta(days=9)).isoformat(), "DEMO · Parent meeting day", "Meeting", "Sample calendar entry.")],
        )
        con.executemany(
            "INSERT INTO student_notes(student_id,note_date,note_type,title,details) VALUES(?,?,?,?,?)",
            [(student_ids["Aarav Demo"], base_day.isoformat(), "Strength", "DEMO · Helpful peer", "Supports classmates during group work."),
             (student_ids["Diya Demo"], base_day.isoformat(), "Support needed", "DEMO · Multiplication fluency", "Benefits from arrays and repeated short practice."),
             (student_ids["Mira Demo"], base_day.isoformat(), "Achievement", "DEMO · Science journal", "Completed a careful plant observation.")],
        )
        con.executemany(
            "INSERT INTO competencies(student_id,competency,level,observed_on,evidence) VALUES(?,?,?,?,?)",
            [(student_ids["Aarav Demo"], "Numeracy", "Developing", base_day.isoformat(), "DEMO · Solves single-digit multiplication with arrays."),
             (student_ids["Mira Demo"], "Scientific inquiry", "Achieved", base_day.isoformat(), "DEMO · Records plant observations over several days.")],
        )
        con.executemany(
            "INSERT INTO parent_contacts(student_id,contact_date,contact_type,summary,next_step) VALUES(?,?,?,?,?)",
            [(student_ids["Diya Demo"], base_day.isoformat(), "Phone call", "DEMO · Discussed confidence with multiplication.", "Share a short practice activity next week.")],
        )
        con.executemany(
            "INSERT INTO timetable(grade,day,period,subject,teacher,room) VALUES(?,?,?,?,?,?)",
            [("4", "Monday", "1", "Mathematics", "Teacher Demo", "Room 4"),
             ("4", "Monday", "2", "EVS", "Teacher Demo", "Room 4"),
             ("5", "Tuesday", "1", "Science", "Teacher Demo", "Room 5")],
        )
        con.executemany(
            "INSERT INTO inventory(item,category,quantity,condition,updated_on) VALUES(?,?,?,?,?)",
            [("DEMO · Number cards", "Teaching aids", 30, "Good", base_day.isoformat()),
             ("DEMO · Measuring cups", "Science equipment", 12, "Good", base_day.isoformat())],
        )
        con.executemany(
            "INSERT INTO teaching_diary(diary_date,grade,subject,topic,coverage,reflection) VALUES(?,?,?,?,?,?)",
            [(base_day.isoformat(), "4", "Mathematics", "Multiplication", "DEMO · Practised arrays and equal groups.", "Use number cards for learners who need more practice."),
             (base_day.isoformat(), "5", "Science", "Plants", "DEMO · Observed leaf shapes.", "Continue the plant journal next lesson.")],
        )
        con.execute("INSERT INTO resources(title,grade,subject,kind,notes,file_path) VALUES(?,?,?,?,?,?)",
                    ("DEMO · Water cycle teaching note", "4", "EVS", "Text resource", "Local sample text for the resource library.", "demo://water-cycle"))

        demo_text = ("DEMO TEACHING NOTE — WATER CYCLE\n\n"
                     "The Sun warms water in rivers, lakes and soil. Evaporation changes liquid water into water vapour. "
                     "As water vapour rises and cools, condensation forms clouds. When droplets become heavy, "
                     "precipitation falls as rain. Water collects in rivers, lakes and the ground, and the cycle continues.\n\n"
                     "Classroom activity: place a little water in a clear sealed bag and tape it to a sunny window. "
                     "Learners can observe droplets forming as a model of evaporation and condensation.\n")
        demo_bytes = demo_text.encode("utf-8")
        digest = hashlib.sha256(demo_bytes).hexdigest()
        cur = con.execute("INSERT INTO documents(filename,sha256) VALUES(?,?)", ("DEMO_water_cycle.txt", digest))
        for chunk in split_chunks(demo_text):
            con.execute("INSERT INTO chunks(document_id,page_no,chunk_text) VALUES(?,?,?)", (cur.lastrowid, 1, chunk))

        for i, (action, detail) in enumerate([
            ("DEMO · Student admission", "Added six fictional learners."),
            ("DEMO · Assessment entry", "Added sample marks across Mathematics, EVS and Science."),
            ("DEMO · Resource indexing", "Indexed local water-cycle teaching note."),
        ]):
            con.execute("INSERT INTO activity(happened_at,action,details) VALUES(?,?,?)",
                        (datetime.now().isoformat(timespec="seconds"), action, detail))
        con.execute("INSERT INTO demo_seed(seed_key,seeded_at) VALUES('v1',?)", (datetime.now().isoformat(timespec="seconds"),))
        con.commit()

def seed_demo_features():
    """Add examples for the seven completed workspaces to existing/new demo DBs."""
    today = date.today()
    with connect() as con:
        con.execute("CREATE TABLE IF NOT EXISTS demo_seed(seed_key TEXT PRIMARY KEY, seeded_at TEXT)")
        if con.execute("SELECT 1 FROM demo_seed WHERE seed_key='v2'").fetchone():
            return
        rows = con.execute("SELECT id,name FROM students WHERE name IN (?, ?, ?)",
                           ("Aarav Demo", "Diya Demo", "Mira Demo")).fetchall()
        ids = {row["name"]: row["id"] for row in rows}
        if len(ids) != 3:
            return
        con.execute("INSERT INTO teaching_aids(grade,subject,topic,title,materials,steps,estimated_cost) VALUES(?,?,?,?,?,?,?)",
                    ("4", "Mathematics", "Multiplication", "DEMO · Bottle-cap arrays", "Clean bottle caps and cardboard",
                     "Arrange caps in equal rows. Learners count the array and write the matching multiplication sentence.", "Reused materials"))
        exam_cur = con.execute("INSERT INTO examinations(title,grade,subject,exam_date,max_marks,notes) VALUES(?,?,?,?,?,?)",
                               ("DEMO · Term mathematics check", "4", "Mathematics", (today + timedelta(days=2)).isoformat(), 20, "Sample schedule only."))
        con.executemany("INSERT INTO exam_results(exam_id,student_id,score,remark) VALUES(?,?,?,?)",
                        [(exam_cur.lastrowid, ids["Aarav Demo"], 15, "DEMO · Good progress"),
                         (exam_cur.lastrowid, ids["Diya Demo"], 10, "DEMO · Practise multiplication facts")])
        con.execute("INSERT INTO learning_recommendations(student_id,created_on,subject,topic,recommendation,target_date) VALUES(?,?,?,?,?,?)",
                    (ids["Diya Demo"], today.isoformat(), "Mathematics", "Multiplication",
                     "DEMO · Practise arrays, then complete five scaffolded multiplication questions.", (today + timedelta(days=14)).isoformat()))
        con.execute("INSERT INTO grade_activities(grade,subject,topic,activity_type,title,materials,instructions) VALUES(?,?,?,?,?,?,?)",
                    ("4", "EVS", "Water cycle", "Hands-on investigation", "DEMO · Water cycle observation bag",
                     "Clear sealed bag, water, marker", "Observe droplets over time and describe evaporation and condensation."))
        con.execute("INSERT INTO multigrade_targets(grade,subject,competency,target,target_date,status) VALUES(?,?,?,?,?,?)",
                    ("4", "Mathematics", "Numeracy", "DEMO · Represent multiplication using arrays and explain the groups.",
                     (today + timedelta(days=14)).isoformat(), "In progress"))
        con.execute("INSERT INTO certificates(certificate_no,student_id,certificate_type,title,award_date,description) VALUES(?,?,?,?,?,?)",
                    ("VX-DEMO-001", ids["Mira Demo"], "Achievement", "DEMO · Curious Scientist", today.isoformat(),
                     "Recognised for careful observations in the plant science journal."))
        con.executemany("INSERT OR IGNORE INTO app_settings(setting_key,setting_value) VALUES(?,?)",
                        [("school_name", "Vision X Demo School"), ("academic_year", str(today.year)), ("grading_scale", "Percentage")])
        con.execute("INSERT INTO demo_seed(seed_key,seeded_at) VALUES('v2',?)", (datetime.now().isoformat(timespec="seconds"),))
        con.commit()

init_db()
if DATA_MODE == "Demo data":
    seed_demo_data()
    seed_demo_features()

stored_pin_hash = get_setting("pin_hash")
if stored_pin_hash and st.session_state.get("authenticated_db") != DB_PATH.name:
    st.title("Vision X local access")
    pin_attempt = st.text_input("Enter your local access PIN", type="password")
    if st.button("Unlock Vision X", type="primary"):
        salt = get_setting("pin_salt")
        _, attempt_hash = make_pin_hash(pin_attempt, salt)
        if hmac.compare_digest(attempt_hash, stored_pin_hash):
            st.session_state["authenticated_db"] = DB_PATH.name
            st.rerun()
        else:
            st.error("That PIN did not match.")
    st.stop()

# Best-effort first-run indexing of supplied PDF resources
if "initial_index_done" not in st.session_state:
    for pdf in SOURCE_DIR.glob("*.pdf"):
        index_pdf(pdf)
    st.session_state.initial_index_done = True

st.title("📚 Vision X V5")
st.caption("Intelligent teaching and school workspace · Multi-agent AI · Local-first · CPU-only · No cloud API keys")
st.info("Your records and knowledge base stay in this project folder. Review generated teaching material before classroom use.")

# Prominent assistant entry point
with st.container(border=True):
    st.subheader("✨ Intelligent Teacher Assistant")
    st.write("Ask in everyday language. The coordinator delegates to specialist agents for student records, assessment, teaching design, and local resource retrieval. An optional local Ollama model can summarize their results.")
    assistant_query = st.text_input("What would you like Vision X to do?", placeholder="e.g. Find Class 6 resources about density and create a worksheet")
    if st.button("Ask Vision X", type="primary", use_container_width=False):
        if assistant_query.strip():
            response = orchestrate(assistant_query.strip())
            st.session_state["assistant_response"] = response
            log("Assistant request", f'{response["intent"]}: {assistant_query[:180]}')
    if st.session_state.get("assistant_response"):
        res = st.session_state["assistant_response"]
        st.markdown(f"**Detected intent:** `{res['intent']}`  ·  **Route:** {res['destination']}")
        st.caption(f"Classifier: {res['classifier']} · Confidence: {res['confidence']:.2f}")
        if res.get("answer"):
            st.markdown("**Local assistant response**")
            st.write(res["answer"])
            st.caption("Generated by a local model from the tool results. Review before using with students.")
        with st.expander("Specialist agent activity"):
            for step in res.get("agents", []):
                st.markdown(f"**{step['agent']}** · {step['status']} — {step['action']}")
        route_category = ("04 · Learning Analytics" if res["intent"] == "remedial_workflow"
                          else INTENT_DEST.get(res["intent"]))
        if route_category in CATEGORIES and st.button("Open suggested workspace", key="assistant_open_route"):
            st.session_state["active_category"] = route_category
            st.rerun()
        if res["content"] is None:
            st.write("I identified the likely task. Open the suggested category below to complete it. Try a more specific request if this route is not correct.")
        elif res["intent"] == "resource_search":
            if not res["content"]:
                st.warning("No indexed text matched this request yet. Add PDFs in Resource Library and click Index documents.")
            for d in res["content"]:
                with st.expander(f'{d["filename"]} · page {d["page"]} · match {d["score"]:.2f}'):
                    st.write(d["text"])
        elif res["intent"] == "remedial_workflow":
            weak = res["content"]["weak_students"]
            questions = res["content"]["remedial_questions"]
            st.markdown("**Step 1 · Students and topics needing support**")
            if weak:
                st.dataframe(pd.DataFrame(weak), use_container_width=True, hide_index=True)
                st.markdown("**Step 2 · Matching practice from the question bank**")
                if questions:
                    st.dataframe(pd.DataFrame(questions), use_container_width=True, hide_index=True)
                else:
                    st.info("No question-bank items match these subjects or topics yet. Add suitable questions in Assessment Centre.")
                st.caption("These are draft recommendations based on assessment averages below 60%; review them before assigning.")
            else:
                st.info("No assessment averages below 60% were found for this class. Add assessment records or try a different class.")
        elif res["intent"] in ("lesson_plan", "multigrade") and isinstance(res["content"], dict):
            plans = res["content"].get("grade_plans") or [res["content"]]
            for plan in plans:
                st.markdown(f"**Grade {plan['grade']} · {plan['subject']} · {plan['topic']} · {plan['duration']} minutes**")
                for stage, detail in plan["stages"]:
                    st.markdown(f"- **{stage}:** {detail}")
            if res.get("references"):
                with st.expander("Supporting local resource passages"):
                    for passage in res["references"]:
                        st.markdown(f"**{passage['filename']} · page {passage['page']}**")
                        st.write(passage["text"])
        elif isinstance(res["content"], list) and res["content"]:
            st.dataframe(pd.DataFrame(res["content"]), use_container_width=True, hide_index=True)
        else:
            st.info("No matching records found yet. Add records in the relevant workspace.")

st.divider()
st.subheader("Explore the 10 Vision X workspaces")
cols = st.columns(2)
for i, (category, features) in enumerate(CATEGORIES.items()):
    with cols[i % 2]:
        with st.container(border=True):
            st.markdown(f"### {category}")
            st.caption(f"{len(features)} integrated feature areas")
            st.write(" · ".join(f[0] for f in features))
            if st.button("Open workspace", key=f"open_{i}", use_container_width=True):
                st.session_state["active_category"] = category
                st.rerun()

active = st.session_state.get("active_category")
if active:
    st.divider()
    st.header(active)
    st.caption("Choose a feature to open its tools. Use Home to return to the dashboard.")
    feature_names = [x[0] for x in CATEGORIES[active]]
    selected_feature = st.selectbox("Feature workspace", feature_names, key="feature_select")
    if st.button("← Home"):
        st.session_state.pop("active_category", None)
        st.rerun()
    st.subheader(selected_feature)
    feature_desc = dict(CATEGORIES[active])[selected_feature]
    st.write(feature_desc)

    if selected_feature == "Teaching Aids & TLM":
        st.caption("Create and save low-cost classroom aid plans using materials you already have.")
        with st.form("teaching_aid_form", clear_on_submit=True):
            a, b = st.columns(2)
            grade = a.selectbox("Grade", [str(x) for x in range(1, 11)], key="aid_grade")
            subject = b.selectbox("Subject", ["Science", "Mathematics", "EVS", "English", "Hindi", "Social Science"], key="aid_subject")
            topic = st.text_input("Topic", key="aid_topic")
            materials = st.text_area("Available / recycled materials", "Paper, cardboard, bottle caps")
            budget = st.text_input("Estimated cost", "Low cost / reused materials")
            submitted = st.form_submit_button("Create teaching aid plan")
        if submitted and topic.strip():
            if subject in ("Mathematics",):
                title = f"{topic.strip()} number model"
                steps = f"1. Prepare cards or counters from: {materials}.\n2. Label or group the pieces to model {topic}.\n3. Ask learners to build an example, explain it, and create a new example for a partner."
            elif subject in ("Science", "EVS"):
                title = f"{topic.strip()} observation model"
                steps = f"1. Arrange the materials: {materials}.\n2. Use them to model or observe one part of {topic}.\n3. Ask learners to record what they notice and explain the result. Follow classroom safety rules."
            else:
                title = f"{topic.strip()} learning cards"
                steps = f"1. Make word, picture, or prompt cards using: {materials}.\n2. Learners sort, match, read, or sequence the cards for {topic}.\n3. Pairs explain one answer and make a new card."
            run("INSERT INTO teaching_aids(grade,subject,topic,title,materials,steps,estimated_cost) VALUES(?,?,?,?,?,?,?)",
                (grade, subject, topic.strip(), title, materials.strip(), steps, budget.strip()))
            log("Teaching aid plan created", f"Grade {grade}: {topic}")
            st.success("Teaching aid plan saved.")
        aids = qdf("SELECT created_at,grade,subject,topic,title,materials,steps,estimated_cost FROM teaching_aids ORDER BY id DESC")
        st.dataframe(aids, use_container_width=True, hide_index=True, alt="Saved teaching aid plans by grade, subject, and topic")
        if not aids.empty:
            st.download_button("Export teaching aid plans CSV", aids.to_csv(index=False).encode("utf-8"), "teaching_aids.csv")

    elif selected_feature == "Examination Management":
        st.markdown("#### Schedule an examination")
        with st.form("exam_schedule_form", clear_on_submit=True):
            title = st.text_input("Examination name", "Term assessment")
            a, b, c = st.columns(3)
            grade = a.selectbox("Grade", [str(x) for x in range(1, 11)], key="exam_grade")
            subject = b.selectbox("Subject", ["Science", "Mathematics", "EVS", "English", "Hindi", "Social Science"], key="exam_subject")
            exam_date = c.date_input("Exam date", date.today())
            maximum = st.number_input("Maximum marks", min_value=1.0, value=20.0, step=1.0)
            notes = st.text_area("Instructions / notes")
            if st.form_submit_button("Save examination") and title.strip():
                run("INSERT INTO examinations(title,grade,subject,exam_date,max_marks,notes) VALUES(?,?,?,?,?,?)",
                    (title.strip(), grade, subject, exam_date.isoformat(), maximum, notes.strip()))
                log("Examination scheduled", f"Grade {grade} {subject}: {title}")
                st.success("Examination saved.")
        exams = qdf("SELECT id,title,grade,subject,exam_date,max_marks,notes FROM examinations ORDER BY exam_date DESC,id DESC")
        st.markdown("#### Exam schedule")
        st.dataframe(exams.drop(columns=["id"]) if not exams.empty else exams, use_container_width=True, hide_index=True, alt="Scheduled examinations with grade, subject, date, and maximum marks")
        if not exams.empty:
            exam_id = st.selectbox("Select exam to enter marks", exams.id.tolist(),
                format_func=lambda x: exams.loc[exams.id == x].iloc[0]["title"] + " · Grade " + exams.loc[exams.id == x].iloc[0]["grade"], key="exam_marks_select")
            chosen = exams.loc[exams.id == exam_id].iloc[0]
            learners = qdf("SELECT id,name FROM students WHERE grade=? ORDER BY name", (chosen.grade,))
            if learners.empty:
                st.info("Add students in this grade before entering exam marks.")
            else:
                with st.form("exam_result_form"):
                    student_id = st.selectbox("Student", learners.id.tolist(), format_func=lambda x: learners.loc[learners.id == x, "name"].iloc[0])
                    score = st.number_input("Score", min_value=0.0, max_value=float(chosen.max_marks), value=0.0, step=1.0)
                    remark = st.text_input("Teacher remark")
                    if st.form_submit_button("Save exam result"):
                        run("INSERT INTO exam_results(exam_id,student_id,score,remark) VALUES(?,?,?,?) "
                            "ON CONFLICT(exam_id,student_id) DO UPDATE SET score=excluded.score,remark=excluded.remark",
                            (exam_id, student_id, score, remark.strip()))
                        log("Exam mark saved", f"Exam {chosen.title}; student ID {student_id}")
                        st.success("Result saved.")
            results = qdf("""SELECT s.name,s.grade,e.title AS examination,e.subject,e.exam_date,
                                  er.score,e.max_marks,er.remark
                           FROM exam_results er JOIN examinations e ON e.id=er.exam_id
                           JOIN students s ON s.id=er.student_id ORDER BY e.exam_date DESC,s.name""")
            st.markdown("#### Mark sheet")
            st.dataframe(results, use_container_width=True, hide_index=True, alt="Student examination marks and remarks")
            if not results.empty:
                st.download_button("Export examination marks CSV", results.to_csv(index=False).encode("utf-8"), "examination_marks.csv")

    elif selected_feature == "Personalised Learning Recommendations":
        st.write("Recommendations are rule-based drafts from recorded marks and attendance. Review them before assigning work.")
        grades = qdf("SELECT DISTINCT grade FROM students WHERE grade IS NOT NULL ORDER BY grade")
        selected_grade = st.selectbox("Grade", ["All"] + grades.grade.astype(str).tolist(), key="recommendation_grade")
        if st.button("Analyse learning records and save recommendations"):
            sql = """SELECT s.id,s.name,s.grade,a.subject,a.topic,
                     AVG(100.0*a.score/NULLIF(a.max_score,0)) AS pct
                     FROM assessments a JOIN students s ON s.id=a.student_id WHERE 1=1"""
            params = []
            if selected_grade != "All":
                sql += " AND s.grade=?"; params.append(selected_grade)
            sql += " GROUP BY s.id,s.name,s.grade,a.subject,a.topic HAVING pct < 70"
            weak_rows = qdf(sql, tuple(params))
            for row in weak_rows.itertuples():
                topic = row.topic or "core skills"
                recommendation = (f"Revisit {topic} in {row.subject} with a short teacher model, "
                                 "then assign 3–5 scaffolded practice questions and check understanding again.")
                existing = qdf("SELECT id FROM learning_recommendations WHERE student_id=? AND subject=? AND topic=? AND status='Open'",
                               (row.id, row.subject, topic))
                if existing.empty:
                    run("INSERT INTO learning_recommendations(student_id,created_on,subject,topic,recommendation,target_date) VALUES(?,?,?,?,?,?)",
                        (row.id, date.today().isoformat(), row.subject, topic, recommendation,
                         (date.today() + timedelta(days=14)).isoformat()))
            if weak_rows.empty:
                st.info("No subject-topic averages below 70% were found for this selection.")
            else:
                log("Learning recommendations generated", f"{len(weak_rows)} assessment gaps")
                st.success(f"Reviewed {len(weak_rows)} learning gap record(s). Recommendations are saved below.")
        recs = qdf("""SELECT s.name,s.grade,r.created_on,r.subject,r.topic,r.recommendation,r.target_date,r.status
                     FROM learning_recommendations r JOIN students s ON s.id=r.student_id
                     WHERE (?='All' OR s.grade=?) ORDER BY r.status,r.target_date,s.name""",
                   (selected_grade, selected_grade))
        st.dataframe(recs, use_container_width=True, hide_index=True, alt="Saved personalized learning recommendations and review dates")
        if not recs.empty:
            st.download_button("Export recommendations CSV", recs.to_csv(index=False).encode("utf-8"), "learning_recommendations.csv")

    elif selected_feature == "Grade-wise Learning Activities":
        with st.form("grade_activity_form", clear_on_submit=True):
            a, b = st.columns(2)
            grade = a.selectbox("Grade", [str(x) for x in range(1, 11)], key="activity_grade")
            subject = b.selectbox("Subject", ["Science", "Mathematics", "EVS", "English", "Hindi", "Social Science"], key="activity_subject")
            topic = st.text_input("Topic", key="activity_topic")
            kind = st.selectbox("Activity style", ["Hands-on investigation", "Pair practice", "Outdoor observation", "Reading and writing", "Problem solving", "Art-integrated learning"])
            materials = st.text_input("Materials available", "Paper and pencils")
            submitted = st.form_submit_button("Create and save activity")
        if submitted and topic.strip():
            grade_num = int(grade)
            support = ("Use pictures, concrete objects, and short oral instructions." if grade_num <= 3 else
                       "Model one example, then let learners work in pairs before independent practice." if grade_num <= 6 else
                       "Ask learners to plan, justify their method, and compare evidence or solutions.")
            title = f"Grade {grade} {subject}: {topic.strip()} — {kind}"
            instructions = (f"Focus: {topic.strip()}. {support} Use {materials or 'available classroom materials'}. "
                            "Finish with a quick learner explanation or exit question.")
            run("INSERT INTO grade_activities(grade,subject,topic,activity_type,title,materials,instructions) VALUES(?,?,?,?,?,?,?)",
                (grade, subject, topic.strip(), kind, title, materials.strip(), instructions))
            log("Grade-wise activity created", title)
            st.success("Activity saved.")
        activities = qdf("SELECT created_at,grade,subject,topic,activity_type,title,materials,instructions FROM grade_activities ORDER BY id DESC")
        st.dataframe(activities, use_container_width=True, hide_index=True, alt="Grade-wise activities with materials and instructions")
        if not activities.empty:
            st.download_button("Export learning activities CSV", activities.to_csv(index=False).encode("utf-8"), "grade_learning_activities.csv")

    elif selected_feature == "Multigrade Progress Tracker":
        students = qdf("SELECT DISTINCT grade FROM students WHERE grade IS NOT NULL ORDER BY grade")
        grades = students.grade.astype(str).tolist()
        chosen_grades = st.multiselect("Compare grades", grades, default=grades, key="mg_progress_grades")
        if chosen_grades:
            marks = ",".join("?" for _ in chosen_grades)
            progress = qdf(f"""SELECT s.grade,c.competency,c.level,COUNT(*) AS observations,
                                   MAX(c.observed_on) AS latest_observation
                            FROM competencies c JOIN students s ON s.id=c.student_id
                            WHERE s.grade IN ({marks})
                            GROUP BY s.grade,c.competency,c.level
                            ORDER BY s.grade,c.competency,c.level""", tuple(chosen_grades))
            st.markdown("#### Competency progress by grade")
            if progress.empty:
                st.info("No competency records yet. Add observations in Competency Tracker.")
            else:
                st.dataframe(progress, use_container_width=True, hide_index=True, alt="Competency observations compared across selected grades")
                st.download_button("Export multigrade progress CSV", progress.to_csv(index=False).encode("utf-8"), "multigrade_progress.csv")
            with st.form("multigrade_target_form", clear_on_submit=True):
                a, b = st.columns(2)
                target_grade = a.selectbox("Target grade", chosen_grades, key="mg_target_grade")
                target_subject = b.selectbox("Subject", ["Science", "Mathematics", "EVS", "English", "Hindi", "Social Science"])
                competency = st.text_input("Competency / focus")
                target = st.text_area("Group learning target")
                target_date = st.date_input("Review date", date.today() + timedelta(days=30))
                if st.form_submit_button("Save group target") and competency.strip() and target.strip():
                    run("INSERT INTO multigrade_targets(grade,subject,competency,target,target_date) VALUES(?,?,?,?,?)",
                        (target_grade, target_subject, competency.strip(), target.strip(), target_date.isoformat()))
                    log("Multigrade target saved", f"Grade {target_grade}: {competency}")
                    st.success("Group target saved.")
            targets = qdf("SELECT grade,subject,competency,target,target_date,status FROM multigrade_targets ORDER BY target_date")
            st.markdown("#### Group targets")
            st.dataframe(targets[targets.grade.isin(chosen_grades)], use_container_width=True, hide_index=True, alt="Learning targets and review dates by grade")
        else:
            st.info("Add student records to choose grades and track their competencies.")

    elif selected_feature == "Certificates & Achievements":
        students = qdf("SELECT id,name,grade,section FROM students ORDER BY grade,name")
        if students.empty:
            st.info("Add student records before issuing a certificate.")
        else:
            with st.form("certificate_form", clear_on_submit=True):
                student_id = st.selectbox("Student", students.id.tolist(),
                    format_func=lambda x: students.loc[students.id == x, "name"].iloc[0])
                award_type = st.selectbox("Recognition", ["Achievement", "Merit", "Participation", "Improvement", "Attendance", "Leadership"])
                title = st.text_input("Certificate title")
                award_date = st.date_input("Award date", date.today())
                description = st.text_area("Achievement details")
                if st.form_submit_button("Issue certificate") and title.strip():
                    certificate_no = "VX-" + hashlib.sha256(f"{student_id}-{title}-{award_date.isoformat()}-{datetime.now().timestamp()}".encode()).hexdigest()[:10].upper()
                    run("INSERT INTO certificates(certificate_no,student_id,certificate_type,title,award_date,description) VALUES(?,?,?,?,?,?)",
                        (certificate_no, student_id, award_type, title.strip(), award_date.isoformat(), description.strip()))
                    log("Certificate issued", f"{certificate_no}: {title}")
                    st.success(f"Certificate recorded · {certificate_no}")
            awards = qdf("""SELECT c.id,c.certificate_no,s.name,s.grade,c.certificate_type,c.title,c.award_date,c.description
                           FROM certificates c JOIN students s ON s.id=c.student_id ORDER BY c.award_date DESC,c.id DESC""")
            st.dataframe(awards.drop(columns=["id"]) if not awards.empty else awards, use_container_width=True, hide_index=True, alt="Certificates and achievements awarded to students")
            if not awards.empty:
                choice = st.selectbox("Select certificate to download", awards.id.tolist(),
                    format_func=lambda x: awards.loc[awards.id == x].iloc[0]["certificate_no"] + " · " + awards.loc[awards.id == x].iloc[0]["name"], key="certificate_download")
                cert = awards.loc[awards.id == choice].iloc[0]
                cert_lines = ["CERTIFICATE OF RECOGNITION", "", f"This certificate is awarded to {cert['name']} (Grade {cert['grade']})",
                              f"for {cert['title']}.", "", str(cert["description"] or ""), "",
                              f"Recognition: {cert['certificate_type']}", f"Date: {cert['award_date']}",
                              f"Certificate number: {cert['certificate_no']}", "", "School: " + get_setting("school_name", "")]
                st.download_button("Download certificate text", export_txt("Vision X Certificate", cert_lines),
                                   f"certificate_{cert['certificate_no']}.txt")
                safe = lambda value: html_lib.escape(str(value or ""))
                certificate_html = f"""<!doctype html><html><head><meta charset="utf-8"><title>Vision X Certificate</title>
                <style>body{{font-family:Georgia,serif;background:#f4f1e8;padding:4rem;color:#243247}}.certificate{{max-width:900px;margin:auto;background:#fffdf7;border:8px double #9b7a31;padding:4rem;text-align:center}}h1{{font-size:2.5rem;letter-spacing:.12em}}.name{{font-size:2rem;font-weight:bold;margin:2rem}}.details{{margin-top:2rem;line-height:1.8}}@media print{{body{{background:white;padding:0}}.certificate{{max-width:none;min-height:80vh;page-break-inside:avoid}}}}</style></head>
                <body><main class="certificate"><h1>Certificate of Recognition</h1><p>This certificate is awarded to</p>
                <div class="name">{safe(cert['name'])}</div><p>Grade {safe(cert['grade'])}</p>
                <p>in recognition of <strong>{safe(cert['title'])}</strong></p><p>{safe(cert['description'])}</p>
                <div class="details">{safe(get_setting('school_name', ''))}<br>Recognition: {safe(cert['certificate_type'])}<br>
                Date: {safe(cert['award_date'])}<br>Certificate number: {safe(cert['certificate_no'])}</div>
                </main></body></html>"""
                st.download_button("Download print-ready certificate (HTML)", certificate_html.encode("utf-8"),
                                   f"certificate_{cert['certificate_no']}.html", "text/html")

    elif selected_feature == "Application Settings & Security":
        st.markdown("#### School and academic settings")
        with st.form("app_settings_form"):
            school_name = st.text_input("School name", get_setting("school_name", ""))
            a, b = st.columns(2)
            academic_year = a.text_input("Academic year", get_setting("academic_year", str(date.today().year)))
            grading_scale = b.selectbox("Grading scale", ["Percentage", "Letter grades", "Four-point scale"],
                                        index=["Percentage", "Letter grades", "Four-point scale"].index(get_setting("grading_scale", "Percentage")) if get_setting("grading_scale", "Percentage") in ["Percentage", "Letter grades", "Four-point scale"] else 0)
            if st.form_submit_button("Save school settings"):
                set_setting("school_name", school_name.strip())
                set_setting("academic_year", academic_year.strip())
                set_setting("grading_scale", grading_scale)
                log("Application settings updated", school_name.strip() or "School profile")
                st.success("Settings saved to this local database.")
        st.markdown("#### Optional local language model")
        st.caption("Install and run Ollama separately, then choose a model already downloaded on this computer. Vision X accepts loopback endpoints only and sends no requests to cloud APIs.")
        ollama_endpoint = st.text_input("Ollama local endpoint", get_setting("ollama_endpoint", "http://127.0.0.1:11434"), key="ollama_endpoint_setting")
        ollama_model = st.text_input("Installed model name", get_setting("ollama_model", ""), placeholder="For example: a model name shown by Ollama", key="ollama_model_setting")
        if st.button("Save local model settings"):
            parsed_endpoint = urlparse(ollama_endpoint.strip())
            if parsed_endpoint.scheme != "http" or parsed_endpoint.hostname not in {"localhost", "127.0.0.1", "::1"}:
                st.error("Use a local endpoint such as http://127.0.0.1:11434.")
            else:
                set_setting("ollama_endpoint", ollama_endpoint.strip().rstrip("/"))
                set_setting("ollama_model", ollama_model.strip())
                log("Local model settings updated", ollama_model.strip() or "Model disabled")
                st.success("Local model settings saved.")
        if st.button("Check local Ollama connection"):
            try:
                models = list_local_models()
                if models:
                    st.success("Local Ollama is available. Installed models: " + ", ".join(models))
                else:
                    st.info("Ollama responded, but no local models were listed.")
            except Exception as exc:
                st.warning(f"Could not reach local Ollama: {exc}")
        st.markdown("#### Local access PIN")
        st.caption("A PIN prompts for access in a new browser session; use Lock this session in the sidebar to lock it now. The PIN is stored as a salted hash in the selected local database.")
        with st.form("pin_settings_form"):
            disable_pin = st.checkbox("Disable PIN lock")
            new_pin = st.text_input("New PIN (at least 4 characters)", type="password")
            confirm_pin = st.text_input("Confirm new PIN", type="password")
            if st.form_submit_button("Update local access"):
                if disable_pin:
                    run("DELETE FROM app_settings WHERE setting_key IN ('pin_hash','pin_salt')")
                    st.session_state.pop("authenticated_db", None)
                    st.success("PIN lock disabled.")
                elif new_pin:
                    if len(new_pin) < 4:
                        st.error("Use at least 4 characters for the PIN.")
                    elif new_pin != confirm_pin:
                        st.error("The PIN entries do not match.")
                    else:
                        salt, pin_hash = make_pin_hash(new_pin)
                        set_setting("pin_salt", salt)
                        set_setting("pin_hash", pin_hash)
                        st.session_state["authenticated_db"] = DB_PATH.name
                        log("Local access PIN updated", "PIN hash saved")
                        st.success("Local access PIN updated.")
                else:
                    st.info("Enter a new PIN or select Disable PIN lock.")
        st.caption(f"Current data set: {DATA_MODE}. Settings apply only to {DB_PATH.name}.")

    # Teaching tools
    elif selected_feature == "Lesson Planning Studio":
        with st.form("lesson_form"):
            a,b,c = st.columns(3)
            subject = a.selectbox("Subject",["Science","Mathematics","EVS","English","Hindi","Social Science"])
            grade = b.selectbox("Grade",["2","3","4","5","6","7","8","9","10"])
            duration = c.selectbox("Duration (minutes)",[30,40,45,60])
            topic = st.text_input("Topic", "Water cycle")
            objectives = st.text_area("Learning objectives", "Learners will explain the key stages and give an example.")
            submitted = st.form_submit_button("Create lesson plan")
        if submitted:
            plan = make_plan(subject,topic,grade,duration)
            lines=[f"Subject: {subject}",f"Grade: {grade}",f"Topic: {topic}",f"Objectives: {objectives}"]
            lines += [f"{n}: {d}" for n,d in plan["stages"]]
            st.session_state["lesson_export"] = lines
            for n,d in plan["stages"]:
                st.markdown(f"**{n}** — {d}")
            log("Lesson plan created",topic)
        if st.session_state.get("lesson_export"):
            st.download_button("Download lesson plan TXT",export_txt("Vision X Lesson Plan",st.session_state["lesson_export"]), "lesson_plan.txt")

    elif selected_feature in ("Worksheet & Assignment Studio","Question Paper Designer","Question Bank","Examination & Quiz Builder"):
        st.markdown("#### Search the sample question bank")
        a,b,c = st.columns(3)
        grade_filter = a.selectbox("Grade",["All"]+[str(x) for x in range(2,11)])
        subject_filter = b.selectbox("Subject",["All","Science","EVS","Mathematics","English","Hindi"])
        topic_filter = c.text_input("Topic contains")
        sql = "SELECT id,grade,subject,topic,difficulty,kind,question,answer,source FROM question_bank WHERE 1=1"
        params=[]
        if grade_filter!="All": sql+=" AND grade=?"; params.append(grade_filter)
        if subject_filter!="All": sql+=" AND subject=?"; params.append(subject_filter)
        if topic_filter: sql+=" AND topic LIKE ?"; params.append(f"%{topic_filter}%")
        bank=qdf(sql+" ORDER BY grade,subject,topic",params)
        st.dataframe(bank,use_container_width=True,hide_index=True)
        with st.expander("Add a question"):
            with st.form("add_question"):
                g=st.selectbox("Grade",["4","6","9","10"])
                s=st.selectbox("Subject",["Science","EVS","Mathematics","English","Hindi"])
                t=st.text_input("Topic")
                d=st.selectbox("Difficulty",["Easy","Medium","Challenging"])
                question=st.text_area("Question")
                answer=st.text_area("Answer / marking points")
                if st.form_submit_button("Save question") and question.strip():
                    run("INSERT INTO question_bank(grade,subject,topic,difficulty,kind,question,answer,source) VALUES(?,?,?,?,?,?,?,?)",
                        (g,s,t,d,"Teacher-created",question,answer,"Teacher-created"))
                    log("Question added",t); st.success("Question saved.")
        with st.expander("Generate a worksheet from matching bank questions"):
            g=st.selectbox("Worksheet grade",["4","6","9","10"],key="wg")
            topic=st.text_input("Worksheet topic", "water",key="wt")
            n=st.slider("Maximum questions",1,15,5)
            if st.button("Build worksheet"):
                qs=qdf("SELECT question,answer FROM question_bank WHERE grade=? AND (topic LIKE ? OR question LIKE ?) LIMIT ?",
                       (g,f"%{topic}%",f"%{topic}%",n))
                if qs.empty: st.warning("No matching questions. Try a broader topic or add questions.")
                else:
                    st.session_state["worksheet"] = qs
                    st.dataframe(qs[["question"]],use_container_width=True,hide_index=True)
            if st.session_state.get("worksheet") is not None:
                w=st.session_state["worksheet"]
                txt=["QUESTIONS"]+[f"{i+1}. {r.question}" for i,r in w.iterrows()]
                txt += ["","ANSWER KEY"]+[f"{i+1}. {r.answer}" for i,r in w.iterrows()]
                st.download_button("Download worksheet + key",export_txt("Vision X Worksheet",txt),"worksheet.txt")

    elif selected_feature in ("Student Admission & Profiles","Class & Student Records","Student Management"):
        with st.form("student_add",clear_on_submit=True):
            name=st.text_input("Student name")
            a,b,c=st.columns(3)
            grade=a.selectbox("Grade",[str(x) for x in range(1,11)])
            section=b.text_input("Section","A")
            roll=c.text_input("Roll number")
            guardian=st.text_input("Guardian name")
            phone=st.text_input("Contact number")
            if st.form_submit_button("Add student") and name.strip():
                run("INSERT INTO students(name,grade,section,roll_no,guardian,phone) VALUES(?,?,?,?,?,?)",
                    (name,grade,section,roll,guardian,phone))
                log("Student added",name); st.success("Student record saved.")
        st.dataframe(qdf("SELECT id,name,grade,section,roll_no,guardian,phone FROM students ORDER BY grade,roll_no"),use_container_width=True,hide_index=True)

    elif selected_feature == "Smart Attendance":
        students=qdf("SELECT id,name,grade FROM students ORDER BY grade,name")
        if students.empty: st.info("Add students first in Student Admission & Profiles.")
        else:
            day=st.date_input("Attendance date",date.today())
            chosen_grade=st.selectbox("Grade",sorted(students.grade.dropna().unique().tolist()))
            subset=students[students.grade==chosen_grade]
            for row in subset.itertuples():
                status=st.selectbox(row.name,["Present","Absent","Late"],key=f"att_{row.id}_{day}")
                if st.button(f"Save {row.name}",key=f"saveatt_{row.id}"):
                    run("INSERT INTO attendance(student_id,day,status) VALUES(?,?,?) ON CONFLICT(student_id,day) DO UPDATE SET status=excluded.status",
                        (row.id,day.isoformat(),status))
                    log("Attendance saved",f"{row.name}: {status}"); st.success("Saved.")
        st.dataframe(qdf("SELECT a.day,s.name,s.grade,a.status FROM attendance a JOIN students s ON s.id=a.student_id ORDER BY a.day DESC"),use_container_width=True,hide_index=True)

    elif selected_feature in ("Marks & Grading Manager","Answer Evaluation Studio","Student Performance Dashboard","Learning Gap Detector","Competency Tracker","Class & School Analytics"):
        students=qdf("SELECT id,name,grade FROM students ORDER BY grade,name")
        if not students.empty:
            with st.form("assessment_add"):
                student=st.selectbox("Student",students.id.tolist(),format_func=lambda x: students.loc[students.id==x,"name"].iloc[0])
                subject=st.selectbox("Subject",["Science","Mathematics","EVS","English","Hindi","Social Science"])
                topic=st.text_input("Topic")
                score=st.number_input("Score",min_value=0.0,value=5.0)
                maximum=st.number_input("Maximum marks",min_value=1.0,value=10.0)
                if st.form_submit_button("Save assessment"):
                    run("INSERT INTO assessments(student_id,subject,topic,assessment_date,score,max_score) VALUES(?,?,?,?,?,?)",
                        (student,subject,topic,date.today().isoformat(),score,maximum))
                    log("Assessment saved",topic); st.success("Score saved.")
        data=qdf("""SELECT s.name,s.grade,a.subject,a.topic,a.assessment_date,a.score,a.max_score,
                    ROUND(100.0*a.score/NULLIF(a.max_score,0),1) AS percentage
                    FROM assessments a JOIN students s ON s.id=a.student_id ORDER BY a.assessment_date DESC""")
        st.dataframe(data,use_container_width=True,hide_index=True)
        if not data.empty:
            st.bar_chart(data.groupby("name")["percentage"].mean())
            st.download_button("Export performance CSV",data.to_csv(index=False).encode(), "performance.csv")

    elif selected_feature in ("Teaching Material Library","Lesson & Worksheet Repository","Question & Activity Bank","Resource Organisation","Resource Import & Export"):
        st.write("Add local PDFs or text resources. PDFs are indexed on this computer; no upload leaves your device.")
        uploads=st.file_uploader("Add PDF or TXT resources",type=["pdf","txt"],accept_multiple_files=True)
        if uploads:
            for up in uploads:
                dest=SOURCE_DIR / Path(up.name).name
                dest.write_bytes(up.getvalue())
                st.success(f"Saved {up.name}")
        if st.button("Index / refresh local documents"):
            total=0
            for p in SOURCE_DIR.iterdir():
                if p.suffix.lower()==".pdf":
                    n,msg=index_pdf(p); total+=n
                elif p.suffix.lower()==".txt":
                    raw=p.read_text(encoding="utf-8",errors="ignore")
                    digest=hashlib.sha256(raw.encode()).hexdigest()
                    with connect() as con:
                        old=con.execute("SELECT id,sha256 FROM documents WHERE filename=?",(p.name,)).fetchone()
                        if not old or old["sha256"]!=digest:
                            if old:
                                con.execute("DELETE FROM chunks WHERE document_id=?",(old["id"],)); con.execute("DELETE FROM documents WHERE id=?",(old["id"],))
                            cur=con.execute("INSERT INTO documents(filename,sha256) VALUES(?,?)",(p.name,digest))
                            for ch in split_chunks(raw):
                                con.execute("INSERT INTO chunks(document_id,page_no,chunk_text) VALUES(?,?,?)",(cur.lastrowid,0,ch))
                            con.commit(); total+=1
            st.success(f"Index refreshed. Added {total} chunks.")
        st.dataframe(qdf("SELECT filename,added_at FROM documents ORDER BY filename"),use_container_width=True,hide_index=True)
        rq=st.text_input("Search local knowledge base",key="rag_q")
        if st.button("Search RAG"):
            st.session_state["rag_results"]=retrieve(rq,8)
        for d in st.session_state.get("rag_results",[]):
            with st.expander(f'{d["filename"]} · page {d["page"]}'):
                st.write(d["text"])

    elif selected_feature == "Backup & Restore Centre":
        if DB_PATH.exists():
            st.download_button("Download database backup",DB_PATH.read_bytes(),f"vision_x_v5_backup_{date.today()}.db","application/x-sqlite3")
        backup=st.file_uploader("Restore SQLite backup",type=["db"])
        if backup and st.button("Restore backup"):
            check=DATA_DIR/"restore_check.db"; check.write_bytes(backup.getvalue())
            try:
                with sqlite3.connect(check) as con:
                    tables={r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                if {"students","attendance","assessments","question_bank"}.issubset(tables):
                    shutil.copy2(DB_PATH,DATA_DIR/f"before_restore_{datetime.now():%Y%m%d_%H%M%S}.db")
                    shutil.copy2(check,DB_PATH); st.success("Restored. Refresh the app.")
                else: st.error("This is not a compatible Vision X V5 backup.")
            finally: check.unlink(missing_ok=True)

    elif selected_feature == "Homework & Assignment Manager":
        with st.form("homework_form"):
            g=st.selectbox("Grade",[str(x) for x in range(1,11)])
            s=st.selectbox("Subject",["Science","Mathematics","EVS","English","Hindi"])
            title=st.text_input("Homework title")
            details=st.text_area("Instructions")
            due=st.date_input("Due date")
            if st.form_submit_button("Assign homework") and title.strip():
                run("INSERT INTO homework(grade,subject,title,details,due_date) VALUES(?,?,?,?,?)",(g,s,title,details,due.isoformat()))
                log("Homework assigned",title); st.success("Homework saved.")
        st.dataframe(qdf("SELECT * FROM homework ORDER BY due_date"),use_container_width=True,hide_index=True)

    elif selected_feature == "Academic Calendar":
        with st.form("event_form"):
            day=st.date_input("Event date",key="event_date")
            title=st.text_input("Event title")
            kind=st.selectbox("Type",["Exam","Holiday","Meeting","School event","Activity"])
            notes=st.text_area("Notes")
            if st.form_submit_button("Save event") and title.strip():
                run("INSERT INTO events(event_date,title,category,notes) VALUES(?,?,?,?)",(day.isoformat(),title,kind,notes))
                log("Calendar event",title); st.success("Event saved.")
        st.dataframe(qdf("SELECT * FROM events ORDER BY event_date"),use_container_width=True,hide_index=True)

    elif selected_feature == "Activity & Audit History":
        st.dataframe(qdf("SELECT * FROM activity ORDER BY id DESC LIMIT 500"),use_container_width=True,hide_index=True)

    elif selected_feature == "Database Manager":
        with connect() as con:
            integrity=con.execute("PRAGMA integrity_check").fetchone()[0]
            tables=qdf("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
        st.metric("SQLite integrity",integrity)
        st.dataframe(tables,use_container_width=True,hide_index=True)

    elif selected_feature == "Import & Export Centre":
        students=qdf("SELECT * FROM students")
        st.download_button("Export students CSV",students.to_csv(index=False).encode(),"students.csv")
        incoming=st.file_uploader("Import students CSV",type=["csv"])
        if incoming and st.button("Import student rows"):
            df=pd.read_csv(incoming).fillna("")
            if "name" not in df.columns: st.error("CSV must contain a 'name' column.")
            else:
                with connect() as con:
                    for _,r in df.iterrows():
                        con.execute("INSERT INTO students(name,grade,section,roll_no,guardian,phone) VALUES(?,?,?,?,?,?)",
                          (str(r.get("name","")),str(r.get("grade","")),str(r.get("section","")),str(r.get("roll_no","")),str(r.get("guardian","")),str(r.get("phone",""))))
                log("Students imported",len(df)); st.success(f"Imported {len(df)} rows.")

    elif selected_feature == "Combined-Class Lesson Planner":
        with st.form("multi_form"):
            grades=st.multiselect("Grades",["2","3","4","5","6","7","8","9","10"],default=["4","5"])
            subject=st.selectbox("Subject",["Science","Mathematics","EVS","English"])
            topic=st.text_input("Shared theme","Water")
            if st.form_submit_button("Create differentiated outline"):
                st.markdown(f"**Shared theme:** {topic}")
                for g in grades:
                    st.markdown(f"**Grade {g}:** core explanation → guided task → independent practice → quick check.")
                st.caption("Teacher should adapt learning outcomes to the local curriculum.")
    elif selected_feature in ("Student Portfolio","Student Behaviour & Wellbeing"):
        students = qdf("SELECT id,name,grade,section FROM students ORDER BY grade,name")
        if students.empty:
            st.info("Add students first in Student Admission & Profiles.")
        else:
            sid = st.selectbox("Student", students.id.tolist(),
                format_func=lambda x: students.loc[students.id == x, "name"].iloc[0],
                key="notes_student")
            with st.form("student_note_form", clear_on_submit=True):
                note_type = st.selectbox("Record type",
                    ["Achievement","Project","Participation","Certificate","Behaviour observation","Strength","Support needed"])
                note_date = st.date_input("Date", date.today())
                note_title = st.text_input("Title")
                note_details = st.text_area("Details / teacher observation")
                if st.form_submit_button("Save student record") and note_title.strip():
                    run("INSERT INTO student_notes(student_id,note_date,note_type,title,details) VALUES(?,?,?,?,?)",
                        (sid, note_date.isoformat(), note_type, note_title.strip(), note_details.strip()))
                    log("Student portfolio note", f"Student ID {sid}: {note_title}")
                    st.success("Record saved.")
            st.dataframe(qdf("""SELECT note_date,note_type,title,details FROM student_notes
                                WHERE student_id=? ORDER BY note_date DESC""", (sid,)),
                         use_container_width=True, hide_index=True)

    elif selected_feature == "Teaching Diary & Planner":
        with st.form("diary_form", clear_on_submit=True):
            diary_date = st.date_input("Diary date", date.today())
            a, b = st.columns(2)
            grade = a.selectbox("Grade", [str(x) for x in range(1, 11)])
            subject = b.selectbox("Subject", ["Science","Mathematics","EVS","English","Hindi","Social Science"])
            topic = st.text_input("Topic / chapter")
            coverage = st.text_area("Syllabus coverage and class notes")
            reflection = st.text_area("Reflection / follow-up")
            if st.form_submit_button("Save diary entry") and topic.strip():
                run("INSERT INTO teaching_diary(diary_date,grade,subject,topic,coverage,reflection) VALUES(?,?,?,?,?,?)",
                    (diary_date.isoformat(), grade, subject, topic, coverage, reflection))
                log("Teaching diary entry", f"Grade {grade}: {topic}")
                st.success("Diary entry saved.")
        diary = qdf("SELECT * FROM teaching_diary ORDER BY diary_date DESC")
        st.dataframe(diary, use_container_width=True, hide_index=True)
        if not diary.empty:
            st.download_button("Export diary CSV", diary.to_csv(index=False).encode("utf-8"), "teaching_diary.csv")

    elif selected_feature in ("Student Report Card","Monthly Progress Report"):
        students = qdf("SELECT id,name,grade,section,roll_no FROM students ORDER BY grade,name")
        if students.empty:
            st.info("Add students and records before creating a report.")
        else:
            sid = st.selectbox("Select student", students.id.tolist(),
                format_func=lambda x: students.loc[students.id == x, "name"].iloc[0],
                key="report_student")
            summary = student_summary(sid)
            s = summary["student"]
            st.subheader(f"Progress summary: {s['name']}")
            st.caption(f"Grade {s['grade']} · Section {s['section']} · Roll {s['roll_no']}")
            a, b = st.columns(2)
            a.metric("Attendance", f"{summary['attendance_pct']:.1f}%" if summary["attendance_pct"] is not None else "No data")
            b.metric("Attendance records", summary["attendance_total"])
            st.markdown("**Subject performance**")
            st.dataframe(summary["marks"], use_container_width=True, hide_index=True)
            st.markdown("**Recent portfolio / teacher observations**")
            st.dataframe(summary["notes"], use_container_width=True, hide_index=True)
            lines = [f"Student: {s['name']}", f"Grade: {s['grade']}", f"Section: {s['section']}"]
            lines.append("Attendance: " + (f"{summary['attendance_pct']:.1f}%" if summary["attendance_pct"] is not None else "Not recorded"))
            lines += ["", "SUBJECT PERFORMANCE"]
            for row in summary["marks"].itertuples():
                lines.append(f"{row.subject}: {row.avg_pct:.1f}% across {row.assessments} assessment(s)")
            lines += ["", "TEACHER NOTES"]
            for row in summary["notes"].itertuples():
                lines.append(f"{row.note_date} · {row.note_type} · {row.title}: {row.details}")
            st.download_button("Download student progress report",
                export_txt("Vision X Student Progress Report", lines), "student_progress_report.txt")

    elif selected_feature in ("Parent Communication Centre","Parent-Teacher Meeting Manager"):
        students = qdf("SELECT id,name,grade FROM students ORDER BY grade,name")
        if students.empty:
            st.info("Add students first.")
        else:
            sid = st.selectbox("Student", students.id.tolist(),
                format_func=lambda x: students.loc[students.id == x, "name"].iloc[0],
                key="parent_student")
            with st.form("parent_contact_form", clear_on_submit=True):
                contact_date = st.date_input("Date", date.today())
                contact_type = st.selectbox("Interaction", ["Phone call","In-person meeting","Parent-teacher meeting","Message","Follow-up"])
                summary = st.text_area("Discussion summary")
                next_step = st.text_area("Agreed action / next step")
                if st.form_submit_button("Save communication record") and (summary.strip() or next_step.strip()):
                    run("INSERT INTO parent_contacts(student_id,contact_date,contact_type,summary,next_step) VALUES(?,?,?,?,?)",
                        (sid, contact_date.isoformat(), contact_type, summary, next_step))
                    log("Parent communication", f"Student ID {sid}: {contact_type}")
                    st.success("Communication record saved.")
            st.dataframe(qdf("""SELECT contact_date,contact_type,summary,next_step
                                FROM parent_contacts WHERE student_id=? ORDER BY contact_date DESC""", (sid,)),
                         use_container_width=True, hide_index=True)

    elif selected_feature == "Competency Tracker":
        students = qdf("SELECT id,name,grade FROM students ORDER BY grade,name")
        if students.empty:
            st.info("Add students first.")
        else:
            with st.form("competency_form", clear_on_submit=True):
                sid = st.selectbox("Student", students.id.tolist(),
                    format_func=lambda x: students.loc[students.id == x, "name"].iloc[0])
                competency = st.selectbox("Competency",
                    ["Reading","Writing","Numeracy","Comprehension","Problem-solving","Scientific inquiry","Communication"])
                level = st.selectbox("Current level", ["Needs support","Developing","Achieved","Advanced"])
                observed = st.date_input("Observed on", date.today())
                evidence = st.text_area("Evidence / observation")
                if st.form_submit_button("Save competency") and evidence.strip():
                    run("INSERT INTO competencies(student_id,competency,level,observed_on,evidence) VALUES(?,?,?,?,?)",
                        (sid, competency, level, observed.isoformat(), evidence))
                    log("Competency recorded", f"Student ID {sid}: {competency} - {level}")
                    st.success("Competency record saved.")
            records = qdf("""SELECT s.name,s.grade,c.competency,c.level,c.observed_on,c.evidence
                             FROM competencies c JOIN students s ON s.id=c.student_id
                             ORDER BY c.observed_on DESC""")
            st.dataframe(records, use_container_width=True, hide_index=True)

    elif selected_feature in ("Timetable & Scheduling","Teacher Administration"):
        with st.form("timetable_form", clear_on_submit=True):
            a, b, c = st.columns(3)
            grade = a.selectbox("Grade", [str(x) for x in range(1, 11)])
            day = b.selectbox("Day", ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday"])
            period = c.selectbox("Period", [str(x) for x in range(1, 9)])
            a, b, c = st.columns(3)
            subject = a.selectbox("Subject", ["Science","Mathematics","EVS","English","Hindi","Social Science","Art","Sports"])
            teacher = b.text_input("Teacher")
            room = c.text_input("Room")
            if st.form_submit_button("Add timetable slot") and subject:
                run("INSERT INTO timetable(grade,day,period,subject,teacher,room) VALUES(?,?,?,?,?,?)",
                    (grade, day, period, subject, teacher, room))
                log("Timetable slot added", f"Grade {grade}, {day}, period {period}")
                st.success("Timetable slot saved.")
        timetable = qdf("SELECT * FROM timetable ORDER BY grade, CASE day WHEN 'Monday' THEN 1 WHEN 'Tuesday' THEN 2 WHEN 'Wednesday' THEN 3 WHEN 'Thursday' THEN 4 WHEN 'Friday' THEN 5 ELSE 6 END, CAST(period AS INTEGER)")
        st.dataframe(timetable, use_container_width=True, hide_index=True)
        if not timetable.empty:
            st.download_button("Export timetable CSV", timetable.to_csv(index=False).encode("utf-8"), "timetable.csv")

    elif selected_feature == "School Inventory & Events":
        with st.form("inventory_form", clear_on_submit=True):
            item = st.text_input("Item name")
            a, b, c = st.columns(3)
            category = a.selectbox("Category", ["Books","Stationery","Sports","Science equipment","Furniture","Digital equipment","Other"])
            quantity = b.number_input("Quantity", min_value=0, step=1, value=1)
            condition = c.selectbox("Condition", ["Good","Needs repair","Unusable"])
            if st.form_submit_button("Save / add inventory item") and item.strip():
                existing = qdf("SELECT id,quantity FROM inventory WHERE item=? AND category=?", (item.strip(), category))
                if existing.empty:
                    run("INSERT INTO inventory(item,category,quantity,condition,updated_on) VALUES(?,?,?,?,?)",
                        (item.strip(), category, int(quantity), condition, date.today().isoformat()))
                else:
                    run("UPDATE inventory SET quantity=?,condition=?,updated_on=? WHERE id=?",
                        (int(quantity), condition, date.today().isoformat(), int(existing.iloc[0]["id"])))
                log("Inventory updated", item.strip())
                st.success("Inventory saved.")
        stock = qdf("SELECT * FROM inventory ORDER BY category,item")
        st.dataframe(stock, use_container_width=True, hide_index=True)
        if not stock.empty:
            st.download_button("Export inventory CSV", stock.to_csv(index=False).encode("utf-8"), "school_inventory.csv")

    elif selected_feature == "Student Grouping Studio":
        students = qdf("SELECT id,name,grade FROM students ORDER BY grade,name")
        if students.empty:
            st.info("Add students first to create groups.")
        else:
            grades = sorted(students.grade.dropna().unique().tolist())
            selected_grades = st.multiselect("Include grades", grades, default=grades[:2])
            group_count = st.slider("Number of mixed groups", 2, 8, 3)
            if st.button("Create balanced groups"):
                pool = students[students.grade.isin(selected_grades)].copy()
                pool = pool.sample(frac=1, random_state=17).reset_index(drop=True)
                groups = [[] for _ in range(group_count)]
                for i, row in pool.iterrows():
                    groups[i % group_count].append(f"{row['name']} (Grade {row['grade']})")
                st.session_state["generated_groups"] = groups
            for i, group in enumerate(st.session_state.get("generated_groups", []), 1):
                st.markdown(f"**Group {i}**")
                st.write(", ".join(group) if group else "No students assigned.")

    elif selected_feature == "Rotation & Learning Stations":
        with st.form("station_form"):
            stations = st.text_area("Stations (one per line)", "Teacher-led instruction\nIndependent practice\nPeer learning\nHands-on activity")
            minutes = st.number_input("Minutes per station", min_value=5, max_value=60, value=15, step=5)
            if st.form_submit_button("Create rotation plan"):
                names = [x.strip() for x in stations.splitlines() if x.strip()]
                for i, name in enumerate(names):
                    st.write(f"**Rotation {i+1} · {i*int(minutes):02d}–{(i+1)*int(minutes):02d} min:** {name}")
                st.caption(f"Total rotation time: {len(names)*int(minutes)} minutes.")

    elif selected_feature in ("Mathematics Games","Language Learning Games","Memory & Brain Games","Interactive Quiz Arena","Rewards & Challenges"):
        st.write("A simple offline practice activity. Scores are kept in this browser session.")
        if selected_feature == "Mathematics Games":
            if "math_game" not in st.session_state:
                a, b = random.randint(2, 20), random.randint(2, 20)
                st.session_state["math_game"] = (a, b, a*b)
            a, b, answer = st.session_state["math_game"]
            st.subheader(f"What is {a} × {b}?")
            guess = st.number_input("Your answer", step=1, key="math_guess")
            if st.button("Check answer"):
                if int(guess) == answer:
                    st.success("Correct! Well done.")
                    st.session_state["game_score"] = st.session_state.get("game_score", 0) + 1
                else:
                    st.info(f"Not quite. The answer is {answer}.")
                a, b = random.randint(2, 20), random.randint(2, 20)
                st.session_state["math_game"] = (a, b, a*b)
                st.rerun()
            st.metric("Correct answers this session", st.session_state.get("game_score", 0))
        else:
            bank = qdf("SELECT id,grade,subject,topic,question,answer FROM question_bank ORDER BY RANDOM() LIMIT 1")
            if bank.empty:
                st.info("Add questions to the Question Bank to use this quiz.")
            else:
                q = bank.iloc[0]
                st.write(f"**{q['subject']} · Grade {q['grade']} · {q['topic']}**")
                st.write(q["question"])
                response = st.text_area("Your answer", key="activity_answer")
                if st.button("Reveal answer"):
                    st.info(str(q["answer"]))

    else:
        st.info("This feature area is included in the V5 navigation. Its dedicated workflow is planned for the next implementation increment; the shared assistant, database, resource search, question bank and core classroom workflows are active.")

st.sidebar.title("Vision X V5")
st.sidebar.caption("Offline-first teacher workspace")
if DATA_MODE == "Demo data":
    st.sidebar.info("Showing fictional demo records. Personal data is stored separately.")
else:
    st.sidebar.success("Personal SQLite database ready")
st.sidebar.write(f"Questions in bank: {qdf('SELECT COUNT(*) AS n FROM question_bank').iloc[0,0]}")
st.sidebar.write(f"Indexed documents: {qdf('SELECT COUNT(*) AS n FROM documents').iloc[0,0]}")
st.sidebar.caption(f"Active database: {DB_PATH.name} · Back up before editing records.")
if get_setting("pin_hash") and st.session_state.get("authenticated_db") == DB_PATH.name:
    if st.sidebar.button("Lock this session"):
        st.session_state.pop("authenticated_db", None)
        st.rerun()
