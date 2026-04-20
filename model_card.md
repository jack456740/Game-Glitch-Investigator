# DebugMate Model Card

## Model Purpose
DebugMate provides AI-assisted bug analysis and safe fix previews for a Streamlit guessing-game sandbox. It is designed for learning/debugging workflows, not autonomous production patching.

## How AI Was Used
- Analysis: maps user bug descriptions to likely bug categories and causes.
- Patch preview: proposes known safe patch templates for recognized categories.
- Guardrails: restricts patch application to approved templates and shows reliability guidance before apply.

## One Correct AI Suggestion
- Suggestion: for reversed hint behavior, swap the high/low hint branches so guesses above the secret return "Too High" / "Go LOWER".
- Why it worked: this exactly matches the intended game comparison logic and restored expected hint direction.

## One Incorrect Or Misleading AI Suggestion
- Suggestion: directly patch app.py to always reset secret on difficulty change when fixing the secret-reset bug.
- Why it was wrong: in this sandbox, secret-reset behavior is intentionally controlled by a toggle. Direct source patching made the bug harder to reproduce via toggle.
- How it was verified: manual UI checks showed toggling secret_reset_bug no longer reproduced the bug consistently; behavior was corrected by using toggle repair for this sandbox case.

## Limitations
- Pattern matching is template/rule based and may miss refactored or semantically equivalent code.
- Confidence is heuristic and not a correctness proof.
- Only known bug categories are supported for safe auto-fix.

## Future Improvements
- Add AST-aware matching to reduce brittle text-pattern dependence.
- Add richer test-backed validation after each suggested fix.
- Expand category coverage while preserving approval guardrails.
