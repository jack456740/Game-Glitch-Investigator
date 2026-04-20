# 💭 Reflection: Game Glitch Investigator

## 1. What was broken when I started

The first runnable version looked playable, but several behaviors were inconsistent or misleading. The hint direction was one of the obvious issues, and attempt-limit behavior could be off depending on the logic path. Difficulty ranges were also inconsistent over iterations, which made debugging confusing because "correct" behavior changed between files. Later, when adding sandbox toggles, I also saw state-related issues where toggle-based bugs and code-based patch expectations did not always align.

## 2. How I used AI as a teammate

I used Copilot-style assistance to speed up code edits, connect modules, and generate structured checks. One correct AI suggestion was to defer Streamlit toggle updates to the next rerun using a pending key in session state; this resolved a StreamlitAPIException about modifying widget keys after instantiation, and I verified it by reproducing and then eliminating the crash. One misleading suggestion was an early difficulty-range patch direction that converted correct ranges into buggy ones; I verified the mistake by printing range outputs with bug flag on/off and seeing the mapping was reversed from the intended behavior.

## 3. Debugging and testing fixes

I treated a bug as fixed only after both behavior checks and tests agreed. I repeatedly ran `pytest -q` to confirm no regressions in existing logic tests, and I ran targeted snippets to print range behavior with `difficulty_range_bug` on/off. I also used workflow checks in `evaluate_system.py` to confirm detection, patch preview availability, and guardrail behavior together. AI helped propose these quick targeted checks, but I still had to verify expected values manually.

## 4. What I learned about Streamlit reruns and state

Streamlit reruns the script from top to bottom after almost every interaction, so ordering of state writes matters a lot. Widget-backed keys cannot always be mutated later in the same run after widget creation, which caused a real exception in this project. Session state is the source of truth across reruns, but it needs deliberate patterns (like staged/pending updates) to avoid race-like UI behavior. I would explain it as: "every click reruns your script, and session_state is the memory that survives between those reruns."

## 5. Looking ahead

One habit I will keep is pairing every logic change with a tiny behavior probe (for example, printing function outputs for both normal and bug-toggle conditions). Next time, I would ask AI for smaller, explicitly constrained patches earlier to reduce accidental direction reversals in templates. This project made me treat AI-generated code as a fast draft, not a trusted final answer. AI was valuable, but correctness still depended on deliberate checks and exact expected outputs.
