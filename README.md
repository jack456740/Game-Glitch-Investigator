# DebugMate: A Reliable AI Bug Analysis Assistant for Streamlit Games
DebugMate is an AI-assisted debugging system that analyzes bug descriptions, generates safe patch suggestions, and applies verified fixes with built-in guardrails.

## 🎥 Demo Video

https://www.loom.com/share/REPLACE_WITH_YOUR_LINK

Test run video (showing pytest execution): https://www.loom.com/share/REPLACE_WITH_TEST_RUN_VIDEO_LINK

Test file reference: [tests/test_game_logic.py](tests/test_game_logic.py)

DebugMate is a Streamlit guessing game with a controlled bug sandbox and an AI-style assistant for analysis and repair previews. The app stays playable while you intentionally inject bugs, describe symptoms, and test safe fix flows.

## Quick Start

```bash
pip install -r requirements.txt
python -m streamlit run app.py
```

## Overview

This project started as a number-guessing game and evolved into a debugging sandbox. You can toggle known bugs, see how behavior changes, ask DebugMate to analyze likely issues, preview safe patches, and apply or verify fixes.

## Base Project And Original Scope

The sandbox supports intentional bugs such as:

- incorrect high and low hints
- extra attempt allowed after the limit
- difficulty range mismatches
- secret not resetting on difficulty change
- invalid input history recording behavior

The reusable gameplay logic now lives in logic_utils.py, while the Streamlit UI remains in app.py.

## New AI Feature

DebugMate includes two assistant flows in the app:

- Bug Analysis panel: likely active bug, likely cause, and confidence
- Auto-Fix panel: patch preview for known safe categories

Bug text analysis is implemented in ai_debugger.py.

## Reliability And Guardrail Feature

DebugMate includes a reliability guardrail that maps confidence to High/Medium/Low reliability guidance. Low-confidence paths are flagged for manual review.

The reliability check is implemented in reliability_checker.py.

## Fix Modes

- Source Patch: exact approved source pattern matched and patched.
- Source Pattern Patch: normalized pattern match succeeded (whitespace-tolerant), then patched.
- Toggle Repair: fallback sandbox fix that disables the active bug toggle when source pattern patching is not applied.

## Project Files

- app.py: Streamlit UI, bug toggles, analysis panel, auto-fix actions
- logic_utils.py: gameplay logic and bug verification helpers
- ai_debugger.py: bug text analysis and toggle-context analysis
- patch_generator.py: safe patch templates and preview generation
- safe_patch_applier.py: approved patch application with backups
- reliability_checker.py: confidence-to-reliability mapping
- evaluate_system.py: benchmark and sandbox workflow checks

## Architecture Diagram

```
User Input
   ↓
Streamlit UI (app.py)
   ↓
AI Debugger (ai_debugger.py)
   ↓
Patch Generator (patch_generator.py)
   ↓
Reliability Checker (reliability_checker.py)
   ↓
Safe Patch Applier (safe_patch_applier.py)
   ↓
Verification (logic_utils.py)
   ↓
Output to UI
```

## Setup Instructions

1. Create and activate a Python environment.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

## Run The App

Start the Streamlit application from the project root:

```bash
python -m streamlit run app.py
```

## Run The Evaluation Script

Run the DebugMate evaluator from the project root:

```bash
python evaluate_system.py
```

This script does not require Streamlit to run.

## Screenshot

![DebugMate App](assets/screenshot.png)

## Sample Bug Inputs And Outputs

### Example 1

Input: `The hint says go higher even when my guess is above the secret.`

Expected output: Incorrect high/low hint logic; reversed comparison branches; fix swaps hint direction.

### Example 2

Input: `Hard and normal ranges seem reversed.`

Expected output: Difficulty ranges reversed; Normal/Hard mapping mismatch; fix restores Easy=1..20, Normal=1..50, Hard=1..100.

### Example 3

Input: `After I hit the limit, I still get one more guess.`

Expected output: Extra attempt allowed after limit; off-by-one attempt check; fix ends game at limit.

## Limitations

- DebugMate uses rule-based matching and known safe templates.
- Auto-fix is intentionally limited to known patch categories.
- Confidence values are heuristic and not proof of correctness.
- The evaluation script is scenario-based, not a full production test suite.
