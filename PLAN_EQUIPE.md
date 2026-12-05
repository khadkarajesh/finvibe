# Team plan v2: the final stretch (14:45 → 16:00)

Submission at **16:00**: GitHub repo, short demo video, link to the Langfuse project.
The product runs end to end (see `README.md`). This plan says who finishes what.

---

## 0. For each member's coding assistant (Claude Code or ChatGPT)

You help **one** person. Ask them their role (A, B, Qi or D) if they have not said it.

1. Read `README.md` and `ARCHITECTURE.md`, then only the section of that role (§2).
2. The code is in `riskloop/`. **Do not change** `schema.sql`, nor the names of tables, columns or models. If it is necessary, stop and say so.
3. Run the commands from `riskloop/` with `../.venv/bin/python`. ClickHouse is **local** (`CH_MODE=local`): the venue Wi-Fi blocks ClickHouse Cloud.
4. After each step, show the proof (command output or query). No "it's done" without proof.
5. No leak from the future, no invented data, no secret in the code or in git (`.env` is ignored).
6. Small, frequent commits. Run `git pull --rebase` before `git push`. **Code freeze at 15:20.**

---

## 1. Status at 14:45 (done and checked)

- [x] Data in ClickHouse:
  - CAC 40 (Yahoo), 1,155 days;
  - Hacker News, 1,680 days of daily numbers and 8,392 finance headlines.
- [x] 643 forecasts × 4 models (`hist_sim`, `ewma`, `timestral`, `timestral_news`), with metrics split between development and test.
- [x] Model chosen on development: `timestral_news`. News fixes the calibration (the Kupiec test goes from 0.026 to 0.59).
- [x] Loop: 73 exceptions. 14 error-agent investigations (Mistral Large and Small), report in `riskloop/reports/error_report.md`.
- [x] Product agent: recommendation for 07/12/2026 in `PENDING_APPROVAL`.
- [x] Langfuse: one session per run with the traces `forecast_run`, `riskloop_loop`, `riskloop_decision` and `evaluation`, scores, and `injection_resisted = 1`.
- [ ] Human gate (`approve.py`): **to do during the demo, by a human**.
- [ ] `label_accuracy`: needs the human labels (role B).
- [ ] Data in ClickHouse Cloud: only through a phone hotspot (role Qi).
- [ ] Video and submission (role D).

---

## 2. Roles until 16:00

### A, Finance 1: read and defend the results (14:45–15:20)

- Prepare 3 sentences on the results table of the README:
  - what 90 % coverage, the Kupiec test and the pinball loss are;
  - why "not beating EWMA on the test" is still an honest result;
  - what the news brings in development.
- Check on 3 exception days (19/09/2024, 03/04/2025 and one `MODEL_MISS`) that the agent's explanation is right, with a real source.
- **Proof**: 3 sentences written in the shared pitch doc.

### B, Finance 2: human labels and pitch (14:45–15:15)

- Open `riskloop/eval/labels_template.csv`: it contains the 14 investigated days.
- For each day, fill in `label` **without looking at the agent's label**, with this rule:
  - `NEWS_SHOCK`: a news item published the day before or the same day explains the direction and size of the move;
  - `MODEL_MISS`: large move with no identifiable news;
  - `DATA_ISSUE`: wrong price or public holiday;
  - `UNKNOWN`: every other case.
- Also fill in `labeled_by` and `note`, then save as `riskloop/eval/labels.csv`.
- Run `cd riskloop && ../.venv/bin/python eval.py`: the `label_accuracy` score goes to Langfuse.
- Write the video script (§3).
- **Proof**: the line `label_accuracy: X % on 14 days` in the output of `eval.py`.

### Qi, Tech 1: data option and ClickHouse Cloud (14:45–15:20)

1. **ClickHouse Cloud** (10 min):
   - switch to the phone hotspot;
   - set `CH_MODE=cloud` in `.env`;
   - rerun `ingest.py` then `forecast.py`, and `loop.py --no-llm` if time allows;
   - then go back to `CH_MODE=local`.

   **Proof**: a `SELECT count() FROM forecasts` in the Cloud console.
2. **Option** (20 min at most, otherwise we cut it): VIX as a covariate, **or** `mistral-embed` embeddings of the headlines reduced to 2 numbers. It is a new model next to the others, and we do **not** change the final test model afterwards.

### D, Tech 2: Langfuse, video, submission (14:45–16:00)

- Check in Langfuse the session `riskloop-LVMH-b7422c00` (4 traces) and the cost per run.
- **Done**: the 4 traces of the LVMH session are public, with the links at the top of the README. Put them in the submission.
- To also give access to the whole project, two ways:
  - invite its members to the project (Settings → Members, Viewer role);
  - make the key traces public (Share button on each trace) and put those links in the submission.
- Record the video at 15:20 (§3).
- Re-read the README, push the last commit, then submit before 15:50: repo link, video, Langfuse link.

---

## 3. Video (3 minutes at most)

1. **The problem** (20 s): "Claire has 100,000 € on the CAC 40. What is the risk tomorrow, and should she hedge?"
2. **The data in ClickHouse** (20 s): Yahoo prices, Hacker News news turned into 4 numbers per day.
3. **The forecasts** (30 s): the output of `forecast.py`, with 643 days, 4 models, development and test, and the effect of news in development.
4. **The error agent** (40 s): the Langfuse trace of 03/04/2025 (tariffs), with the tools called, then the label and the suggestion.
5. **The product agent** (30 s): the message for Monday, its limits, then `approve.py` live (the human gate).
6. **Observability** (20 s): the Langfuse scores and the cost per run.

---

## 4. What we never cut

- The repo pushed with the README.
- The video.
- The Langfuse link.
- The human gate shown in the demo.
- The submission before 16:00.

The VIX or embeddings option and the copy to the Cloud come **after** these points.
