from __future__ import annotations

from dataclasses import dataclass
from difflib import unified_diff
from pathlib import Path
from typing import Dict, List, Tuple

from ai_debugger import analyze_bug_report


SAFE_BUG_TYPES = {
    "difficulty ranges reversed",
    "incorrect high/low hint logic",
    "extra attempt allowed after limit",
    "invalid guesses handled incorrectly",
    "difficulty change does not reset secret",
}


@dataclass
class PatchTemplate:
    bug_type: str
    target_file: str
    old_text_pattern: str
    new_replacement_text: str
    alternate_old_text_patterns: Tuple[str, ...] = ()


PATCH_TEMPLATES: Dict[str, List[PatchTemplate]] = {
    "difficulty ranges reversed": [
        PatchTemplate(
            bug_type="difficulty ranges reversed",
            target_file="logic_utils.py",
            old_text_pattern=(
                "    if difficulty == \"Easy\":\n"
                "        return 1, 20\n"
                "    if difficulty == \"Normal\":\n"
                "        return 1, 100\n"
                "    if difficulty == \"Hard\":\n"
                "        return 1, 50\n"
            ),
            new_replacement_text=(
                "    if difficulty == \"Easy\":\n"
                "        return 1, 20\n"
                "    if difficulty == \"Normal\":\n"
                "        return 1, 50\n"
                "    if difficulty == \"Hard\":\n"
                "        return 1, 100\n"
            ),
            alternate_old_text_patterns=(
                "    if difficulty == \"Easy\":\n"
                "        return 1, 20\n"
                "    elif difficulty == \"Normal\":\n"
                "        return 1, 100\n"
                "    elif difficulty == \"Hard\":\n"
                "        return 1, 50\n",
            ),
        ),
        PatchTemplate(
            bug_type="difficulty ranges reversed",
            target_file="logic_utils.py",
            old_text_pattern=(
                "    if difficulty == \"Normal\":\n"
                "        return 1, 100\n"
                "    if difficulty == \"Hard\":\n"
                "        return 1, 50\n"
            ),
            new_replacement_text=(
                "    if difficulty == \"Normal\":\n"
                "        return 1, 50\n"
                "    if difficulty == \"Hard\":\n"
                "        return 1, 100\n"
            ),
        ),
    ],
    "incorrect high/low hint logic": [
        PatchTemplate(
            bug_type="incorrect high/low hint logic",
            target_file="logic_utils.py",
            old_text_pattern=(
                "    if guess == secret:\n"
                "        outcome, message = \"Win\", \"🎉 Correct!\"\n"
                "    elif guess > secret:\n"
                "        outcome, message = \"Too Low\", \"📈 Go HIGHER!\"\n"
                "    else:\n"
                "        outcome, message = \"Too High\", \"📉 Go LOWER!\"\n"
            ),
            new_replacement_text=(
                "    if guess == secret:\n"
                "        outcome, message = \"Win\", \"🎉 Correct!\"\n"
                "    elif guess > secret:\n"
                "        outcome, message = \"Too High\", \"📉 Go LOWER!\"\n"
                "    else:\n"
                "        outcome, message = \"Too Low\", \"📈 Go HIGHER!\"\n"
            ),
            alternate_old_text_patterns=(
                "    if guess == secret:\n"
                "        outcome, message = \"Win\", \"🎉 Correct!\"\n"
                "    if guess > secret:\n"
                "        outcome, message = \"Too Low\", \"📈 Go HIGHER!\"\n"
                "    else:\n"
                "        outcome, message = \"Too High\", \"📉 Go LOWER!\"\n",
            ),
        ),
        PatchTemplate(
            bug_type="incorrect high/low hint logic",
            target_file="logic_utils.py",
            old_text_pattern=(
                "    if guess == secret:\n"
                "        outcome, message = \"Win\", \"Correct!\"\n"
                "    elif guess > secret:\n"
                "        outcome, message = \"Too Low\", \"Go HIGHER!\"\n"
                "    else:\n"
                "        outcome, message = \"Too High\", \"Go LOWER!\"\n"
            ),
            new_replacement_text=(
                "    if guess == secret:\n"
                "        outcome, message = \"Win\", \"Correct!\"\n"
                "    elif guess > secret:\n"
                "        outcome, message = \"Too High\", \"Go LOWER!\"\n"
                "    else:\n"
                "        outcome, message = \"Too Low\", \"Go HIGHER!\"\n"
            ),
        ),
    ],
    "extra attempt allowed after limit": [
        PatchTemplate(
            bug_type="extra attempt allowed after limit",
            target_file="app.py",
            old_text_pattern="            if st.session_state.attempts > attempt_limit:\n",
            new_replacement_text="            if st.session_state.attempts >= attempt_limit:\n",
            alternate_old_text_patterns=(
                "            if st.session_state.attempts > max_attempts:\n",
            ),
        ),
        PatchTemplate(
            bug_type="extra attempt allowed after limit",
            target_file="app.py",
            old_text_pattern="            if st.session_state.attempts == attempt_limit + 1:\n",
            new_replacement_text="            if st.session_state.attempts >= attempt_limit:\n",
        ),
    ],
    "invalid guesses handled incorrectly": [
        PatchTemplate(
            bug_type="invalid guesses handled incorrectly",
            target_file="logic_utils.py",
            old_text_pattern=(
                "    # Controlled bug injection: when bug is ON, invalid entries are accepted as raw history values.\n"
                "    # When bug is OFF, invalid input should not be recorded (return None).\n"
                "    if bug_flags.get(\"invalid_input_history_bug\"):\n"
                "        return raw_guess\n"
                "    return raw_guess\n"
            ),
            new_replacement_text=(
                "    # Controlled bug injection: when bug is ON, invalid entries are accepted as raw history values.\n"
                "    # When bug is OFF, invalid input should not be recorded (return None).\n"
                "    if bug_flags.get(\"invalid_input_history_bug\"):\n"
                "        return raw_guess\n"
                "    return None\n"
            ),
            alternate_old_text_patterns=(
                "    if bug_flags.get(\"invalid_input_history_bug\"):\n"
                "        return raw_guess\n"
                "    return raw_guess\n",
            ),
        ),
    ],
    "difficulty change does not reset secret": [
        PatchTemplate(
            bug_type="difficulty change does not reset secret",
            target_file="app.py",
            old_text_pattern=(
                "if \"secret\" not in st.session_state:\n"
                "    st.session_state.secret = random.randint(low, high)\n"
            ),
            new_replacement_text=(
                "if \"secret\" not in st.session_state:\n"
                "    st.session_state.secret = random.randint(low, high)\n"
                "\n"
                "if \"last_difficulty\" not in st.session_state:\n"
                "    st.session_state.last_difficulty = difficulty\n"
                "\n"
                "if st.session_state.last_difficulty != difficulty:\n"
                "    st.session_state.secret = random.randint(low, high)\n"
                "    st.session_state.attempts = 0\n"
                "    st.session_state.status = \"playing\"\n"
                "    st.session_state.history = []\n"
                "    st.session_state.last_difficulty = difficulty\n"
                "    st.info(\"Difficulty changed. Secret and attempts were reset.\")\n"
            ),
            alternate_old_text_patterns=(
                "if \"secret\" not in st.session_state:\n"
                "    st.session_state.secret = random.randint(low, high)\n"
                "st.session_state.last_difficulty = difficulty\n",
            ),
        ),
        PatchTemplate(
            bug_type="difficulty change does not reset secret",
            target_file="app.py",
            old_text_pattern=(
                "if \"secret\" not in st.session_state:\n"
                "    st.session_state.secret = random.randint(low, high)\n"
            ),
            new_replacement_text=(
                "if \"secret\" not in st.session_state:\n"
                "    st.session_state.secret = random.randint(low, high)\n"
                "\n"
                "if st.session_state.get(\"last_difficulty\") != difficulty:\n"
                "    st.session_state.secret = random.randint(low, high)\n"
                "    st.session_state.attempts = 0\n"
                "    st.session_state.status = \"playing\"\n"
                "    st.session_state.history = []\n"
                "\n"
                "st.session_state.last_difficulty = difficulty\n"
            ),
        ),
    ],
}


BUG_TYPE_KEYWORDS: Dict[str, List[str]] = {
    "difficulty ranges reversed": [
        "range",
        "ranges",
        "reversed",
        "backwards",
        "swapped",
        "hard",
        "easy",
        "normal",
    ],
    "incorrect high/low hint logic": [
        "hint",
        "hints",
        "higher",
        "lower",
        "too high",
        "too low",
        "reversed hint",
        "wrong hint",
    ],
    "extra attempt allowed after limit": [
        "extra attempt",
        "extra try",
        "one more try",
        "after limit",
        "attempt limit",
        "off by one",
        "too many guesses",
    ],
    "invalid guesses handled incorrectly": [
        "invalid",
        "non-numeric",
        "not a number",
        "whole number",
        "out of range",
        "decimal",
        "float",
        "input",
        "parse",
        "validation",
    ],
    "difficulty change does not reset secret": [
        "change difficulty",
        "switch difficulty",
        "switching difficulty",
        "difficulty change",
        "secret not reset",
        "does not reset",
        "keeps old secret",
    ],
}


def _line_number_for_index(content: str, idx: int) -> int:
    return content[:idx].count("\n") + 1


def _diff_for_patch(target_file: str, old_text: str, new_text: str) -> str:
    return "\n".join(
        unified_diff(
            old_text.splitlines(),
            new_text.splitlines(),
            fromfile=f"a/{target_file}",
            tofile=f"b/{target_file}",
            lineterm="",
        )
    )


def get_patch_spec_for_bug_type(project_root: Path, bug_type: str, confidence: float) -> dict:
    base = {
        "bug_type": bug_type,
        "target_file": None,
        "old_text_pattern": None,
        "new_replacement_text": None,
        "confidence": confidence,
        "can_apply": False,
        "reason": "No known safe patch available.",
    }

    if bug_type not in SAFE_BUG_TYPES:
        base["reason"] = "Patching is restricted to known bug patterns only."
        return base

    templates = PATCH_TEMPLATES.get(bug_type, [])
    for template in templates:
        target_path = project_root / template.target_file
        if not target_path.exists():
            continue

        content = target_path.read_text(encoding="utf-8")
        idx = content.find(template.old_text_pattern)
        if idx == -1:
            continue

        return {
            "bug_type": template.bug_type,
            "target_file": template.target_file,
            "old_text_pattern": template.old_text_pattern,
            "new_replacement_text": template.new_replacement_text,
            "confidence": confidence,
            "line": _line_number_for_index(content, idx),
            "diff": _diff_for_patch(
                template.target_file,
                template.old_text_pattern,
                template.new_replacement_text,
            ),
            "can_apply": True,
            "reason": "Safe known patch generated.",
        }

    base["reason"] = "Known pattern did not match current file contents."
    return base


def generate_patch_spec_from_description(project_root: Path, description: str) -> dict:
    analysis = analyze_bug_report(description)
    bug_type = analysis.get("safe_category", "unknown")
    inferred_score = 0
    if bug_type == "unknown":
        bug_type, inferred_score = _infer_bug_type_from_text(description)

    confidence = float(analysis.get("confidence", 0.0))
    if analysis.get("safe_category", "unknown") == "unknown" and bug_type != "unknown":
        confidence = 0.85 if inferred_score >= 2 else 0.72

    patch = get_patch_spec_for_bug_type(project_root, bug_type, confidence)
    return {
        "analysis": analysis,
        "patch": patch,
    }


def _confidence_label(score: float) -> str:
    if score >= 0.85:
        return "High"
    if score >= 0.65:
        return "Medium"
    return "Low"


def _infer_bug_type_from_text(text: str) -> tuple[str, int]:
    normalized = (text or "").strip().lower()
    if not normalized:
        return "unknown", 0

    best_bug_type = "unknown"
    best_score = 0

    for bug_type, keywords in BUG_TYPE_KEYWORDS.items():
        score = sum(1 for keyword in keywords if keyword in normalized)
        if score > best_score:
            best_bug_type = bug_type
            best_score = score

    if best_score == 0:
        return "unknown", 0

    return best_bug_type, best_score


def generate_patch(bug_text: str) -> dict:
    """Map a bug description to a known safe patch template."""
    analysis = analyze_bug_report(bug_text)
    bug_type = analysis.get("safe_category", "unknown")
    inferred_score = 0
    if bug_type == "unknown":
        bug_type, inferred_score = _infer_bug_type_from_text(bug_text)

    likely_bug = analysis.get("likely_bug", "Unknown")
    if likely_bug == "General gameplay logic issue" and bug_type != "unknown":
        likely_bug = bug_type.title()

    confidence_score = float(analysis.get("confidence", 0.0))
    if analysis.get("safe_category", "unknown") == "unknown" and bug_type != "unknown":
        confidence_score = 0.85 if inferred_score >= 2 else 0.72

    confidence = _confidence_label(confidence_score)

    templates = PATCH_TEMPLATES.get(bug_type, [])
    if templates:
        template = templates[0]
        return {
            "bug": likely_bug,
            "target_file": template.target_file,
            "old": template.old_text_pattern,
            "new": template.new_replacement_text,
            "confidence": confidence,
        }

    return {
        "bug": "Unknown",
        "target_file": None,
        "old": None,
        "new": None,
        "confidence": "Low",
    }


def generate_patch_for_category(category: str) -> dict:
    """Generate a safe patch directly from a known category."""
    templates = PATCH_TEMPLATES.get((category or "").strip().lower(), [])
    if templates:
        template = templates[0]
        # Prefer a template whose old pattern currently exists in the target file.
        for candidate in templates:
            target_path = Path(__file__).resolve().parent / candidate.target_file
            if target_path.exists():
                content = target_path.read_text(encoding="utf-8")
                if candidate.old_text_pattern in content:
                    template = candidate
                    break
                if any(alt in content for alt in candidate.alternate_old_text_patterns):
                    template = candidate
                    break
        return {
            "bug": template.bug_type.title(),
            "target_file": template.target_file,
            "old": template.old_text_pattern,
            "new": template.new_replacement_text,
            "confidence": "High",
        }

    return {
        "bug": "Unknown",
        "target_file": None,
        "old": None,
        "new": None,
        "confidence": "Low",
    }


def generate_patches_for_categories(categories: list) -> list:
    """Generate a safe patch dict for each category, skipping unknowns."""
    patches = []
    for category in categories:
        patch = generate_patch_for_category(category)
        if patch["bug"] != "Unknown":
            patches.append(patch)
    return patches


def generate_patch_from_analysis(analysis: dict, bug_text: str) -> dict:
    """Generate the best patch candidate from an existing analysis result."""
    category = (analysis or {}).get("safe_category", "unknown")
    patch = generate_patch_for_category(category)
    if patch["bug"] == "Unknown":
        patch = generate_patch(bug_text)
    return patch


def generate_patches_for_bug_lines(line_analyses: list) -> list:
    """Generate line-level patch previews from line-level analyses."""
    results = []
    for item in line_analyses:
        line = item.get("line", "")
        analysis = item.get("analysis", {})
        patch = generate_patch_from_analysis(analysis, line)
        results.append({
            "line": line,
            "analysis": analysis,
            "patch": patch,
        })
    return results
