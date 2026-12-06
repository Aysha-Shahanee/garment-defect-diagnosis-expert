# Garment Defect Diagnosis Expert

A **rule-based expert system** for investigating possible causes of sewing and fabric defects in garment manufacturing. Developed as an academic Expert Systems project with Sri Lanka's garment industry as the application context.

The application guides an operator through diagnostic questions, evaluates competing causes, explains the reasoning, and produces a downloadable PDF report. It is an **educational prototype**, not an industrially validated diagnostic tool.

## Supported defects

- Skipped stitches
- Seam puckering
- Thread breakage
- Shade variation
- Fabric holes
- Barré effect

## Features

- **Rule-based knowledge base:** Garment troubleshooting knowledge represented using CLIPS facts and IF–THEN production rules.
- **Forward chaining:** CLIPS evaluates observations and generates evidence for possible causes.
- **Backward verification:** A Python recursive goal resolver checks supporting, opposing, and unresolved evidence for a selected hypothesis.
- **Uncertainty handling:** MYCIN-style signed certainty factors combine supporting and opposing evidence.
- **Incomplete information:** Users can answer **Yes**, **No**, or **Unknown**; unknown observations remain unresolved.
- **Alternative diagnoses:** Multiple candidate causes can be retained and compared.
- **Conflict resolution:** CLIPS manages rule activations and rule priorities (salience).
- **Explainability:** Simple and Technical views show evidence summaries and proof trees.
- **PDF export:** A4 diagnostic reports generated using ReportLab.

## Technology stack

| Technology | Purpose |
| --- | --- |
| CLIPS | Knowledge base and rule-based forward inference |
| CLIPSpy | Python interface to the CLIPS engine |
| Python | Consultation orchestration and recursive backward verification |
| Streamlit | Interactive web interface |
| ReportLab | PDF report generation |

## Project structure

```text
garment-defect-diagnosis-expert/
├── app.py
├── engine.py
├── backward.py
├── knowledge_base/
│   └── garment_expert.clp
├── requirements.txt
├── README.md
└── .gitignore
```

- `app.py` — Streamlit user interface, diagnosis presentation, and PDF download.
- `engine.py` — Consultation state and CLIPSpy/CLIPS integration.
- `backward.py` — Goal-directed recursive evidence verification.
- `knowledge_base/garment_expert.clp` — Rule definitions, facts, diagnostic knowledge, and evidence logic.

## Installation and running

### Prerequisites

- Python **3.10+** (use a version supported by the dependencies on your operating system)
- Internet access for the initial Python package installation

### 1. Download the source

Clone the repository once it is published:

```bash
git clone https://github.com/YOUR_USERNAME/garment-defect-diagnosis-expert.git
cd garment-defect-diagnosis-expert
```

Or download the GitHub ZIP and extract it.

### 2. Set up a virtual environment

**Windows PowerShell:**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**Linux/macOS:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

If you already have a working `.venv`, keep using it; you do not need to recreate it.

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Launch the app

```bash
streamlit run app.py
```

Streamlit usually opens the application at <http://localhost:8501>.

## Example consultation

1. Select **Skipped Stitches** in the sidebar and start a diagnosis.
2. Answer the inspection questions: needle damage, replacement outcome, needle suitability, fabric flagging, and hook timing.
3. View the ranked possible causes and the evidence-strength comparison chart.
4. Select a possible cause to explore the **Simple View** or **Technical View** backward-verification explanation.
5. Download the PDF diagnostic report.

For example, a consultation in which the needle is visibly damaged but replacement does not solve the stitching problem can produce a needle-damage certainty factor of **+0.7143** under the project's current heuristic weights.

## Reasoning approach

**Forward chaining:** The CLIPS engine matches recorded observations to production rules. Matching rules add evidence and update candidate diagnostic beliefs.

**Backward verification:** Python inspects rule-based evidence dependencies for the selected hypothesis. It checks which observations support, oppose, or leave the hypothesis unresolved. This is a separate goal-driven explanation mechanism rather than CLIPS's native forward-chaining execution.

**Certainty factors:** Positive and negative evidence is combined using MYCIN-style formulas. The resulting values represent **heuristic evidence strength, not statistical probabilities**.

## Knowledge sources and validation

The knowledge base was developed and reviewed using textile and sewing references, including:

- Coats — sewing problem troubleshooting guidance
- SCHMETZ — sewing needle troubleshooting guidance
- AATCC — textile appearance and shade assessment guidance
- Additional textile resources on fabric defects and barré effects

These references help justify the **plausibility of diagnostic relationships**; they do **not** supply the project's exact numerical certainty-factor weights. The weights are **project-defined, literature-informed heuristics**.

The implementation has been tested with selected consultation scenarios. It has **not** undergone independent domain-expert validation or a representative factory-case accuracy evaluation. Before industrial use, the rules and weights should be reviewed and tested against actual production cases.

## Future improvements

- Validate diagnosis and weights with garment-industry experts and factory records.
- Expand the defect knowledge base and corrective-action guidance.
- Add a formal regression-test suite and evaluation dataset.
- Consider multilingual operator support.


