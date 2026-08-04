# QuizFall — Complete Guide to Progress & Advisory Calculations (`response.md`)

This document explains all calculations used in QuizFall for **Topic Progress & Advisory**, **Daily Progress**, and **Overall Performance Trends** using formatted mathematical equations and step-by-step practical examples.

---

## 1. Chapter Combined Accuracy Calculation

Each chapter (uploaded PDF note) can be played multiple times. The chapter's overall accuracy is the average score across **all game attempts** played on that chapter.

### Equation:

$$\text{Chapter Accuracy (\%)} = \frac{\sum_{i=1}^{N} \text{Accuracy}_i}{N}$$

Where:
- $N$ = Total number of game sessions played for this chapter.
- $\text{Accuracy}_i$ = Accuracy percentage of session $i$.

### Worked Example:
If you played *Chapter 1 (Newton's Laws)* 3 times and scored **60%**, **70%**, and **80%**:

$$\text{Chapter Accuracy} = \frac{60 + 70 + 80}{3} = \frac{210}{3} = \mathbf{70.0\%}$$

---

## 2. Subject Average Accuracy Calculation

A subject (e.g., *Physics*) contains multiple chapters. The subject's total score is the average of all chapter accuracies belonging to that subject.

### Equation:

$$\text{Subject Accuracy (\%)} = \frac{\sum_{j=1}^{C} \text{Chapter Accuracy}_j}{C}$$

Where:
- $C$ = Total number of chapters in that subject.
- $\text{Chapter Accuracy}_j$ = Combined accuracy score of chapter $j$.

### Worked Example:
If *Physics* has 2 chapters:
- Chapter 1 Accuracy = **70%**
- Chapter 2 Accuracy = **90%**

$$\text{Subject Accuracy} = \frac{70 + 90}{2} = \frac{160}{2} = \mathbf{80.0\%}$$

---

## 3. Chapter Progress Trend ($\Delta$) Calculation

To measure whether your performance is improving or declining over time on a specific chapter, the system calculates the progress trend delta ($\Delta$).

### Scenario A: When you have played 3 or more games ($N \ge 3$)
The system splits all session attempts into the **older 50%** (first half) and **newer 50%** (second half) to compute the net trend:

$$\text{Older Half Avg} = \frac{\sum_{i=1}^{\lfloor N/2 \rfloor} \text{Accuracy}_i}{\lfloor N/2 \rfloor}$$

$$\text{Newer Half Avg} = \frac{\sum_{i=\lfloor N/2 \rfloor + 1}^{N} \text{Accuracy}_i}{N - \lfloor N/2 \rfloor}$$

$$\Delta = \text{Newer Half Avg} - \text{Older Half Avg}$$

#### Worked Example ($N = 4$ attempts):
Scores: `[40%, 60%, 70%, 90%]`
- **Older Half (first 2 games)**: $\frac{40 + 60}{2} = \mathbf{50.0\%}$
- **Newer Half (last 2 games)**: $\frac{70 + 90}{2} = \mathbf{80.0\%}$

$$\Delta = 80.0\% - 50.0\% = \mathbf{+30.0\%} \quad \text{(User improved by 30\%)}$$

---

### Scenario B: When you have played 1 or 2 games ($N < 3$)

$$\Delta = \text{Latest Attempt Accuracy} - \text{First Attempt Accuracy}$$

---

## 4. Overall Improvement Velocity ($V$) Calculation

Improvement Velocity measures your overall trajectory across **all game sessions** across all subjects.

### Equation:

$$V = \text{Average}(\text{Newest 50\% of All Sessions}) - \text{Average}(\text{Oldest 50\% of All Sessions})$$

### Classification Matrix:

| Velocity Range ($V$) | Status Label | Badge Color |
| :--- | :--- | :--- |
| $V > +5.0\%$ | **Improving 📈** | 🟢 Green (`#10b981`) |
| $V < -5.0\%$ | **Declining 📉** | 🔴 Red (`#ef4444`) |
| $-5.0\% \le V \le +5.0\%$ | **Stable 📊** | 🟡 Yellow (`#fbbf24`) |

---

## 5. Daily Progress & Learning Streak Calculation

### A. Total Active Days
Count of unique calendar dates ($D$) on which at least one game session was completed:

$$\text{Active Days} = \text{Count}(\text{Unique Dates with Game Attempts})$$

---

### B. Consecutive Learning Streak ($S$)
Starting from today ($t = \text{date.today()}$), step backward day by day ($t - 1, t - 2, \dots$) as long as a game attempt exists for that date:

$$S = \text{Count of uninterrupted consecutive active days up to today}$$

- If $S \ge 1$: Indicates active daily study.
- If $S = 0$: Prompts user to play a 5-question round today.

---

### C. Today's Real-Time Performance
For all sessions completed on the current date:

$$\text{Today's Accuracy (\%)} = \left( \frac{\text{Today's Total Correct Answers}}{\text{Today's Total Questions Attempted}} \right) \times 100.0$$

---

## 6. Dynamic Advice Statement Matrix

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
