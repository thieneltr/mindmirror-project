# MindMirror - Projekt-Dokumentation

Dieses Repository enthält den Prototyp für die MindMirror-App (Nutzerstudie N=10).

## Architektur
Das Projekt ist in zwei Hauptteile getrennt:
1. **Frontend (`app.py`):** Das Streamlit-Dashboard (User Interface).
2. **API/Backend (`main.py`):** Die FastAPI-Schnittstelle, die das Qwen-Modell steuert.

##  Anleitung für Caro & Kevin (Backend)
Eure Aufgabe ist es, die Dummy-Logik in der `main.py` durch den echten KI-Code zu ersetzen.

### Integration der Features
In der `main.py` findet ihr den Endpunkt `@app.post("/analyze")`. 
Aktuell gibt dieser Zufallswerte zurück. Ihr müsst dort:
1. Eure fertigen Feature-Skripte (z.B. `features.py`) importieren.
2. Die Funktionen für **Sycophancy, Confidence, Failure Risk** und **Drift** aufrufen.
3. Die Ergebnisse in das `AnalysisResponse` Modell einfügen.

### API-Vertrag (WICHTIG!)
Damit das Dashboard nicht abstürzt, müssen die Feldnamen exakt so bleiben:
- `reply`: Der Antworttext der KI.
- `sycophancy_score`: Float (0.0 - 1.0).
- `confidence`: Float (0 - 100).
- `failure_risk`: String ("green", "yellow", "red").
- `drift_label`: String ("normal", "shifted", "severe").

## Setup
1. Virtuelle Umgebung aktivieren: `source .venv/bin/activate`
2. Abhängigkeiten installieren: `pip install -r requirements.txt`
3. API starten: `uvicorn main:app --reload`
4. Dashboard starten: `streamlit run app.py`



Architektur und Workflow des MindMirror-Projekts
Die Architektur unseres Projekts basiert auf einer strikten Trennung von Benutzeroberfläche (Frontend) und Modell-Logik (Backend). 
Dieses Vorgehen ermöglicht es dem Team, parallel zu arbeiten, ohne dass Code-Abhängigkeiten den Fortschritt blockieren.

Das System setzt sich aus drei Kernkomponenten zusammen:

1. Das Frontend (app.py / Streamlit)
Das Dashboard dient ausschließlich der Interaktion mit den Testpersonen (N=10 Studie) und der Visualisierung der Daten. 
Es führt selbst keine Modell-Berechnungen durch. Stattdessen nimmt es die Prompts der Nutzer entgegen, sendet sie an die Schnittstelle und wandelt die zurückkehrenden 
Datenpakete in UI-Elemente (wie Fortschrittsbalken für Confidence oder Warnhinweise für Sycophancy) um.

2. Die API als Middleware (main.py / FastAPI)
Diese Datei ist das zentrale Bindeglied des Projekts. Sie definiert den verbindlichen "API-Vertrag" (Data Schema). Hier ist exakt festgelegt, welche Datentypen und 
Variablen-Namen das Dashboard erwartet (z.B. sycophancy_score als Float, failure_risk als String).
Vorteil für die Entwicklung: Aktuell ist die API so konfiguriert, dass sie Dummy-Daten zurückgibt. Dadurch kann das UI/UX-Design des Dashboards bereits final programmiert 
und getestet werden, unabhängig vom Status des KI-Modells.

3. Das Backend / KI-Logik (features.py / Jupyter Notebooks)
In diesem Bereich findet die eigentliche Verarbeitung durch das Qwen-Modell statt. Die in den Jupyter-Notebooks entwickelten und validierten Methoden (Feature-Extraktion, 
Persona-Vektoren) werden in ausführbare Python-Funktionen (z.B. in eine features.py) überführt.

Zusammenführung (Integration):
Sobald die Backend-Logik fertiggestellt ist, müssen die Modell-Funktionen lediglich in die bestehenden Endpunkte der main.py importiert werden. 
Da die Datenstruktur durch die API bereits vorgegeben ist, fließen die realen Berechnungen der KI ab diesem Moment automatisch und fehlerfrei in das Streamlit-Dashboard –
ganz ohne nachträgliche Anpassungen am Frontend-Code.
