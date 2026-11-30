# level: urgent = pilne, concerning = niepokojące, mild = łagodne, info = informacja
SYMPTOMS = [
    {"id": "open_mouth_breathing", "level": "urgent", "topic": "respiratory",
     "label": "Oddycha z otwartym pyskiem lub słychać świsty i rzężenie"},
    {"id": "nasal_discharge", "level": "urgent", "topic": "respiratory",
     "label": "Bąbelki, śluz lub wydzielina z nosa albo pyska"},
    {"id": "mouth_lesions", "level": "urgent", "topic": "mouth",
     "label": "Zmiany w pysku: ropa, serowate naloty, obrzęk"},
    {"id": "neurological", "level": "urgent", "topic": "neurological",
     "label": "Drżenia, utrata koordynacji, wygięta szyja lub „patrzenie w gwiazdy”"},
    {"id": "injury", "level": "urgent", "topic": "injury",
     "label": "Rana, oparzenie lub widoczne uszkodzenie ciała"},
    {"id": "blood", "level": "urgent", "topic": "bleeding",
     "label": "Krew w odchodach, pysku lub kloace"},
    {"id": "regurgitation", "level": "concerning", "topic": "regurgitation",
     "label": "Zwrócił zjedzony pokarm"},
    {"id": "abnormal_stool", "level": "concerning", "topic": "digestion",
     "label": "Biegunka lub bardzo nietypowe odchody"},
    {"id": "lump", "level": "concerning", "topic": "lump",
     "label": "Guz, zgrubienie lub obrzęk na ciele"},
    {"id": "lethargy", "level": "concerning", "topic": "husbandry",
     "label": "Apatia, osłabienie, słabo reaguje na bodźce"},
    {"id": "mites", "level": "concerning", "topic": "mites",
     "label": "Drobne ruchome kropki na skórze lub w wodzie (roztocza)"},
    {"id": "eye_problem", "level": "concerning", "topic": "shedding",
     "label": "Zmętnione oczy poza okresem wylinki lub zalegające nakładki oczne"},
    {"id": "refusing_food", "level": "mild", "topic": "feeding",
     "label": "Odmawia jedzenia"},
    {"id": "retained_shed", "level": "mild", "topic": "shedding",
     "label": "Zalegająca wylinka (np. na ogonie, wokół oczu)"},
    {"id": "pre_shed", "level": "info", "topic": "shedding",
     "label": "Matowa skóra lub mleczne oczy (zbliża się wylinka)"},
]

SYMPTOM_BY_ID = {s["id"]: s for s in SYMPTOMS}

TOPICS = {s["topic"] for s in SYMPTOMS} | {"humidity"}