# 00 · Setup and Baseline Diagnostic

## 1. Environment

```powershell
python -m venv .venv
```
```powershell
.venv\Scripts\Activate.ps1
```
```powershell
pip install -r requirements.txt
```
```powershell
Copy-Item .env.example .env
```

Fill in `ANTHROPIC_API_KEY` in `.env` (or use `ant auth login` and you don't need a key on disk). Approximate cost of **all** the labs in the repo: a few dollars if you stick to the defaults.

## 2. Generate the notebooks

The labs live as `lab.py` files in *percent* format (run them cell by cell in VS Code/Cursor with "Run Cell"). If you prefer Jupyter:

```powershell
python tools/build_notebooks.py
```

## 3. Baseline diagnostic (30 min, before studying anything)

1. Run [lab.py](lab.py): it checks credentials and models, and shows you how to read `usage` and cost.
2. Take a **short mock exam** to find out where you stand:
   ```powershell
   python tools/quiz.py mock -n 20
   ```
3. Open [docs/exam-blueprint.md](../../docs/exam-blueprint.md) and check off the objectives you have already mastered.
4. Look at your report and adjust the [study plan](../../docs/study-plan.md) to your weak domains:
   ```powershell
   python tools/quiz.py stats
   ```

> The initial mock exam is **not** meant to be passed: it is the baseline against which you will measure progress (just as you would run an eval before changing a prompt — D4.2).
