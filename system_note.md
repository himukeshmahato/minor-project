# QuizFall — System Mechanism Documentation (`system_note.md`)

## 1. Overview
This document details the underlying mechanisms implemented in **QuizFall** for tracking user learning progress, validating accuracy metrics, chunking study content for LLM generation, generating dynamic data-driven advisories, and mitigating AI hallucinations.

---

## Table of Contents
- [1. Overview](#1-overview)
- [2. Accuracy & Score Calculation Mechanism](#2-accuracy--score-calculation-mechanism)
  - [A. Real-Time Attempt Tracking](#a-real-time-attempt-tracking)
  - [B. Mathematical Accuracy Capping](#b-mathematical-accuracy-capping)
  - [C. Dual-Layer Validation](#c-dual-layer-validation)
- [3. Dynamic Progress & Advisory Calculation Mechanism](#3-dynamic-progress--advisory-calculation-mechanism)
  - [A. Chapter-Level Advisory Logic](#a-chapter-level-advisory-logic)
  - [B. Overall Learner Health & Improvement Velocity](#b-overall-learner-health--improvement-velocity)
  - [C. Daily Progress & Learning Streak Calculation](#c-daily-progress--learning-streak-calculation)
  - [D. Targeted Action Cards](#d-targeted-action-cards)
- [4. Text Chunking & LLM Generation Specifications](#4-text-chunking--llm-generation-specifications)
- [5. AI Hallucination Mitigation Mechanisms](#5-ai-hallucination-mitigation-mechanisms)
  - [A. Strict Context Grounding](#a-strict-context-grounding-rag-style-in-context-generation)
  - [B. Explanation-Forced Grounding Rationale](#b-explanation-forced-grounding-rationale)
  - [C. Automated Schema Validation & Post-Filter Safeguards](#c-automated-schema-validation--post-filter-safeguards)
  - [D. Multi-Provider Fallback & Retries](#d-multi-provider-fallback--retries)
  - [E. OCR & Clean Text Pre-Processing](#e-ocr--clean-text-pre-processing)
- [6. Formatted Progress & Advisory Calculations (Math & Worked Examples)](#6-formatted-progress--advisory-calculations-math--worked-examples)
  - [A. Chapter Combined Accuracy Calculation](#a-chapter-combined-accuracy-calculation)
  - [B. Subject Average Accuracy Calculation](#b-subject-average-accuracy-calculation)
  - [C. Chapter Progress Trend Calculation](#c-chapter-progress-trend--calculation)
  - [D. Overall Improvement Velocity Calculation & Matrix](#d-overall-improvement-velocity-v-calculation--matrix)
  - [E. Dynamic Advice Statement Matrix](#e-dynamic-advice-statement-matrix)

---

## 2. Accuracy & Score Calculation Mechanism

### A. Real-Time Attempt Tracking
- During gameplay, each falling question option interactively updates the session attempt log (`attemptLog`).
- Each question attempt is tagged with an explicit status: `'Correct'`, `'Wrong'`, or `'Missed'`.
- Total questions played (`totalQ`) is derived directly from the exact count of attempted questions (`attemptLog.length`).

### B. Mathematical Accuracy Capping
To prevent legacy arithmetic flaws (such as accuracy exceeding 100%), the system enforces strict mathematical boundaries on both client and server layers:

$$\text{Accuracy (\%)} = \min\left(100.0, \max\left(0.0, \text{Round}\left(\frac{\text{Correct Answers}}{\text{Total Questions}} \times 100, 1\right)\right)\right)$$

### C. Dual-Layer Validation
1. **Client-Side (`GameController.js`)**: Calculates `totalQ` from `attemptLog.length` and caps `accuracy` at 100% before API submission.

## 2. Key Technical Keywords & Glossary

| Technical Keyword | Category | Architectural Definition & Role in System |
| :--- | :--- | :--- |
| **Method of Semi-Averages** | Statistical Analytics | Time-series trend analysis splitting chronological game sessions into older 50% and newer 50% halves to compute objective growth ($\Delta$) without noise from isolated score spikes. |
| **Learning Velocity ($V$)** | Analytics Engine | Measures user skill acquisition rate across all subjects by calculating the percentage point difference between recent vs. initial session averages. |
| **RAG Context Grounding** | Artificial Intelligence | Retrieval-Augmented Generation prompt design that bounds LLM context strictly to a 4,000-character extracted document chunk (`text_chunk`). |
| **Axis-Aligned Bounding Box (AABB)** | Physics & Game Loop | 2D collision algorithm (`Phaser.Geom.Intersects.RectangleToRectangle`) calculating bounding box overlap between player paddle and falling blocks. |
| **Chain-of-Thought (CoT) Verification** | Anti-Hallucination | Prompt requirement forcing the LLM to output a 1–2 sentence explanation justifying the answer before returning JSON, reducing option guessing. |
| **PP-OCR / RapidOCR Engine** | Computer Vision | Deep learning OCR architecture utilizing DBNet (text detection), orientation rectification, and SVTR/CRNN (text recognition). |
| **Dual-Phase Asynchronous Execution** | System Pipeline | Synchronously processes Chunk 1 (5 questions) for quick start, then dispatches remaining chunks to a background daemon thread (15 questions/chunk). |
| **Mathematical Accuracy Capping** | Score Validation | Formula $\min(100.0, \max(0.0, \text{Round}(\dots)))$ enforced across client (`GameController.js`) and server (`views.py`) to prevent score overflow. |
| **Consecutive Learning Streak ($S$)** | User Engagement | Database calendar grouping iterating backward from `date.today()` to measure uninterrupted daily study activity. |
| **Web Audio API Synthesis** | Game Audio Engine | Real-time audio engine decoding base64 WAV buffers, executing linear gain crossfades, and triggering spatial gameplay SFX. |
| **PyMuPDF Pixmap Rendering** | Document Parsing | Renders scanned PDF pages into 2x high-resolution image matrices (`fitz.Matrix(2,2)`) when digital text is under the 50-character threshold. |
| **Multi-Provider API Fallback** | Resilience & Reliability | Automatic failover chain (Gemini 2.5 Flash $\rightarrow$ Gemini 2.0 Flash $\rightarrow$ Groq Llama 3.3 $\rightarrow$ Mistral AI) with exponential backoff retries. |

2. **Server-Side (`game/views.py -> submit_score`)**: Re-verifies `total_questions`, `correct_answers`, and `accuracy` directly from `attempt_log` JSON upon POST request to prevent tampered or inaccurate scores.

---

## 3. Dynamic Progress & Advisory Calculation Mechanism

Rather than relying on static, hardcoded threshold strings (e.g., rigid `if x > percentage` statements), the dashboard uses a data-driven dynamic generator that evaluates real-time performance stats and trends using the **Method of Semi-Averages (Split-Half Trend Analysis)** and **Learning Velocity Estimation**.

### Statistical Methodology
- **Method of Semi-Averages**: In time-series analysis, chronological session attempts are divided into two equal halves (Baseline vs. Recent) to compute semi-averages and establish an objective trend direction without noise from isolated score spikes.
- **Split-Half Learning Velocity (Rate of Knowledge Acquisition)**: Measures the rate of skill acquisition by calculating the difference between recent attempt averages and initial attempt averages.

### A. Chapter-Level Advisory Logic
For every study note/chapter, the system computes:
- **`attempts_count`**: Total number of game rounds completed for this chapter.
- **`first_acc` & `latest_acc`**: Accuracy recorded on the initial attempt vs. the most recent attempt.
- **`delta` ($\Delta$)**: Net performance trend calculated via the **Method of Semi-Averages** across **ALL attempts** for that chapter (split-half average comparison when $\text{attempts} \ge 3$: $\text{Recent Half Average} - \text{Older Half Average}$).
- **`gap`**: Remaining gap to achieve 80% mastery ($\max(0, 80.0 - \text{pdf\_avg})$).

#### Dynamic Statement Output Types:
- **First-Time Attempt**: Delivers baseline feedback and prompt to replay (e.g., `"Baseline set at 55.0%. Replay another round to solidify core concepts."`).
- **Positive Trend ($\Delta > 0$)**: Displays exact growth and remaining gap (e.g., `"Improving trend (+15.0% over 4 rounds). Need +5.0% to hit mastery."`).
- **Negative Trend ($\Delta < 0$)**: Highlights drop percentage (e.g., `"Score dropped by 10.0% across 3 sessions (from 80.0% to 70.0%). Review weak concepts."`).
- **Stable Trend ($\Delta = 0$)**: Tracks consistency across rounds (e.g., `"Consistently strong performance (85.0%) across 5 game rounds."`).

---

### B. Overall Learner Health & Improvement Velocity
The system computes macro metrics across all user attempts:

1. **Overall Accuracy (`overall_avg`)**: Aggregated average accuracy across all recorded attempts.
2. **Improvement Velocity**: Compares the average accuracy of the user's oldest 50% of attempts against their newest 50% of attempts:
   $$\text{Velocity} = \text{Average}(\text{Recent 50\% Attempts}) - \text{Average}(\text{Initial 50\% Attempts})$$
   - **$\text{Velocity} > +5\%$**: Marked as **Improving 📈** (Green).
   - **$\text{Velocity} < -5\%$**: Marked as **Declining 📉** (Red).
   - **Otherwise**: Marked as **Stable 📊** (Yellow).

---

### C. Daily Progress & Learning Streak Calculation

Daily progress is calculated using database calendar grouping and date iteration:

1. **Active Days Count (`total_days_active`)**:
   Uses Django's database date truncation query (`all_attempts.dates('started_at', 'day').count()`) to compute the total count of distinct calendar days on which at least one game session was completed.

2. **Consecutive Days Learning Streak (`streak`)**:
   Iterates backward from `date.today()` using `timedelta(days=1)` against the set of unique active dates:
   ```python
   active_dates = set(all_attempts.dates('started_at', 'day'))
   streak = 0
   check_day = date.today()
   while check_day in active_dates:
       streak += 1
       check_day -= timedelta(days=1)
   ```
   - **Streak $\ge 1$**: Indicates active user engagement today.
   - **Streak $= 0$**: Triggers a daily engagement prompt asking the user to complete a 5-question round today.

3. **Today's Real-Time Performance (`today_acc`)**:
   Filters game attempts for the current calendar date (`started_at__date = date.today()`):
   $$\text{Today's Accuracy (\%)} = \frac{\text{Today's Correct Answers}}{\text{Today's Total Questions Attempted}} \times 100.0$$

---

### C. Targeted Action Cards
Dynamic cards generated automatically for user action:
- **Weakest Chapter Focus**: Identifies the single chapter with lowest accuracy below 80% and calculates the precise target gap (`Needs +X% to reach 80% mastery`).
- **Velocity Card**: Displays exact comparison between early vs. recent session averages.
- **Streak Card**: Encourages daily habit retention.

---

## 4. Text Chunking & LLM Generation Specifications

| Parameter | Specification | Purpose |
| :--- | :--- | :--- |
| **Max Chunk Size** | `4,000` characters (~600–800 words) | Optimal context size per prompt for Gemini/LLM providers. |
| **Synchronous Quick Start** | 1 Chunk (`4,000` chars) $\rightarrow$ 5 Questions | Provides instant gameplay start upon PDF upload. |
| **Asynchronous Background Processing** | Up to 4 Chunks $\rightarrow$ 15 Questions / chunk | Generates expanded question pool in a daemon thread (`_bg_generate_questions`). |
| **Max Total Chunks** | 5 Chunks (Max 20,000 characters total) | Cap per document to manage API rate limits and processing overhead. |

---

## 5. AI Hallucination Mitigation Mechanisms

To ensure that questions generated by LLMs (Gemini, Llama, Mistral) are accurate, factually grounded, and free from hallucinations, the system implements a multi-layered anti-hallucination architecture:

### A. Strict Context Grounding (RAG-style In-Context Generation)
- **Bounded Input Scope**: Prompts strictly isolate context to a single extracted text chunk (`text_chunk`).
- **Explicit Instruction Constraints**: System instructions mandate:
  > *"Questions must be clear, educational, and directly based on the text."*
  This prevents the model from injecting outside facts or hallucinating unverified information from its general pretraining data.

### B. Explanation-Forced Grounding Rationale
- Prompts require the LLM to generate an explicit `explanation` field (1–2 sentences) justifying why the selected answer is correct according to the text.
- Forcing explanation rationale acts as a Chain-of-Thought (CoT) verification step, drastically reducing random option guessing or invalid key mapping by the model.

### C. Automated Schema Validation & Post-Filter Safeguards
- Responses are enforced via a strict JSON output template containing explicit option keys (`A`, `B`, `C`, `D`) and `answer`.
- Python ingestion pipelines ([quiz/views.py](file:///c:/Users/mukes/all/college/sem6/Minor%20Project/new/code/testing/learning_with_gaming/game/quiz/views.py)) inspect every generated question:
  - Validates non-empty question text (`q_text`) and valid answer key (`correct_ans`).
  - Automatically discards invalid, malformed, or incomplete model outputs (`if not correct_ans or not q_text: continue`).

### D. Multi-Provider Fallback & Retries
- Includes automated retries (`retries = 2`) with exponential backoff on model errors or rate limits.
- Supports fallback execution across configured model providers (Gemini 2.5 Flash $\rightarrow$ Gemini 2.0 Flash $\rightarrow$ Groq Llama 3.3 $\rightarrow$ Mistral) if a primary provider fails to deliver validated JSON output.

### E. OCR & Clean Text Pre-Processing
- PyMuPDF text parsing combined with RapidOCR fallback guarantees clean, noise-free text extraction from scanned images/PDFs.
- Eliminates corrupted or garbage input text (`re.sub(r"\s+", " ", text)`), which is a primary trigger for LLM hallucinations.

---

## 6. Formatted Progress & Advisory Calculations (Math & Worked Examples)

### A. Chapter Combined Accuracy Calculation
Each chapter (uploaded PDF note) can be played multiple times. The chapter's overall accuracy is the average score across **all game attempts** played on that chapter.

$$\text{Chapter Accuracy (\%)} = \frac{\sum_{i=1}^{N} \text{Accuracy}_i}{N}$$

Where:
- $N$ = Total number of game sessions played for this chapter.
- $\text{Accuracy}_i$ = Accuracy percentage of session $i$.

**Worked Example:** If *Chapter 1 (Newton's Laws)* was played 3 times with scores **60%**, **70%**, and **80%**:
$$\text{Chapter Accuracy} = \frac{60 + 70 + 80}{3} = \frac{210}{3} = \mathbf{70.0\%}$$

---

### B. Subject Average Accuracy Calculation
A subject contains multiple chapters. The subject's total score is the average of all chapter accuracies belonging to that subject.

$$\text{Subject Accuracy (\%)} = \frac{\sum_{j=1}^{C} \text{Chapter Accuracy}_j}{C}$$

Where:
- $C$ = Total number of chapters in that subject.
- $\text{Chapter Accuracy}_j$ = Combined accuracy score of chapter $j$.

**Worked Example:** If *Physics* has 2 chapters (Chapter 1 = **70%**, Chapter 2 = **90%**):
$$\text{Subject Accuracy} = \frac{70 + 90}{2} = \frac{160}{2} = \mathbf{80.0\%}$$

---

### C. Chapter Progress Trend ($\Delta$) Calculation
To measure performance trajectory on a specific chapter:

#### Scenario A: When played 3 or more games ($N \ge 3$)
Using the **Method of Semi-Averages**:
$$\text{Older Half Avg} = \frac{\sum_{i=1}^{\lfloor N/2 \rfloor} \text{Accuracy}_i}{\lfloor N/2 \rfloor}$$

$$\text{Newer Half Avg} = \frac{\sum_{i=\lfloor N/2 \rfloor + 1}^{N} \text{Accuracy}_i}{N - \lfloor N/2 \rfloor}$$

$$\Delta = \text{Newer Half Avg} - \text{Older Half Avg}$$

**Worked Example ($N = 4$ attempts: `[40%, 60%, 70%, 90%]`):**
- **Older Half (first 2 games)**: $\frac{40 + 60}{2} = \mathbf{50.0\%}$
- **Newer Half (last 2 games)**: $\frac{70 + 90}{2} = \mathbf{80.0\%}$
- $\Delta = 80.0\% - 50.0\% = \mathbf{+30.0\%}$ (User improved by 30%)

#### Scenario B: When played 1 or 2 games ($N < 3$)
$$\Delta = \text{Latest Attempt Accuracy} - \text{First Attempt Accuracy}$$

---

### D. Overall Improvement Velocity ($V$) Calculation & Matrix
Improvement Velocity measures trajectory across **all game sessions**:

$$V = \text{Average}(\text{Newest 50\% of All Sessions}) - \text{Average}(\text{Oldest 50\% of All Sessions})$$

| Velocity Range ($V$) | Status Label | Badge Color |
| :--- | :--- | :--- |
| $V > +5.0\%$ | **Improving 📈** | 🟢 Green (`#10b981`) |
| $V < -5.0\%$ | **Declining 📉** | 🔴 Red (`#ef4444`) |
| $-5.0\% \le V \le +5.0\%$ | **Stable 📊** | 🟡 Yellow (`#fbbf24`) |

---

### E. Dynamic Advice Statement Matrix

Based on accuracy ($\text{Acc}$) and progress trend ($\Delta$), the system dynamically generates personalized messages:

| Condition | Generated Advisory Statement |
| :--- | :--- |
| **First Attempt ($N=1$, $\text{Acc} \ge 80\%$)** | *"Strong start at {Acc}%! Replay again later to confirm long-term retention."* |
| **First Attempt ($N=1$, $\text{Acc} < 80\%$)** | *"Baseline set at {Acc}%. Replay another round to solidify core concepts."* |
| **Improving ($\Delta > 0$, $\text{Acc} \ge 80\%$)** | *"Mastery achieved! Up +{ $\Delta$ }% over {N} sessions (latest: {Latest}%)."* |
| **Improving ($\Delta > 0$, $\text{Acc} < 80\%$)** | *"Improving trend (+{ $\Delta$ }% over {N} rounds). Need +{Gap}% to hit mastery."* |
| **Declining ($\Delta < 0$)** | *"Score dropped by { $|\Delta|$ }% across {N} sessions. Review weak concepts."* |
| **Stable ($\Delta = 0$, $\text{Acc} \ge 80\%$)** | *"Consistently strong performance ({Acc}%) across {N} game rounds."* |

Where:
$$\text{Gap} = \max(0, 80.0 - \text{Acc})$$
