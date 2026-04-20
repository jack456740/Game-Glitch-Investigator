import random
import streamlit as st
from ai_debugger import (
    analyze_active_bug_config,
    analyze_bug_with_context,
    analyze_multi_bug_with_context,
    analyze_bug_lines_with_context,
    split_bug_description_lines,
)
from patch_generator import (
    generate_patch,
    generate_patch_for_category,
    generate_patches_for_categories,
    generate_patch_from_analysis,
    generate_patches_for_bug_lines,
)
from reliability_checker import get_reliability_message
from safe_patch_applier import apply_safe_patch
from logic_utils import (
    get_range_for_difficulty,
    get_attempt_limit_for_difficulty,
    parse_guess,
    check_guess,
    update_score_with_flags,
    should_end_game,
    history_entry_for_guess,
    verify_bug_removed,
)

# FIX: Moved reusable logic to logic_utils.py.

BUG_BEFORE_AFTER = {
    "reversed_hint_bug": {
        "before": "Hints say 'Go HIGHER' when your guess is above the secret.",
        "after": "Hints correctly say 'Go LOWER' when your guess is too high.",
    },
    "extra_attempt_bug": {
        "before": "One extra guess is allowed after the attempt limit is reached.",
        "after": "Game ends exactly when the attempt limit is reached.",
    },
    "difficulty_range_bug": {
        "before": "Normal and Hard difficulty ranges are swapped.",
        "after": "Easy=1–20, Normal=1–50, Hard=1–100 as intended.",
    },
    "secret_reset_bug": {
        "before": "Changing difficulty preserves the old secret, attempts, and history.",
        "after": "Changing difficulty resets the secret and clears game state.",
    },
    "invalid_input_history_bug": {
        "before": "Invalid inputs (e.g. 'abc') are counted as attempts and recorded in history.",
        "after": "Invalid inputs are rejected and not recorded.",
    },
}

st.set_page_config(page_title="Glitchy Guesser", page_icon="🎮")

_allowed_toggle_keys = {
    "reversed_hint_bug",
    "extra_attempt_bug",
    "difficulty_range_bug",
    "secret_reset_bug",
    "invalid_input_history_bug",
}

_pending_disable_toggles = []
if "pending_disable_toggle" in st.session_state:
    _pending_disable_toggles.append(st.session_state.pop("pending_disable_toggle"))
if "pending_disable_toggles" in st.session_state:
    _pending_disable_toggles.extend(st.session_state.pop("pending_disable_toggles") or [])

for pending_toggle in dict.fromkeys(_pending_disable_toggles):
    if pending_toggle in _allowed_toggle_keys:
        st.session_state[pending_toggle] = False
        _pending_verify = list(st.session_state.get("pending_verify_toggles", []))
        if pending_toggle not in _pending_verify:
            _pending_verify.append(pending_toggle)
        st.session_state["pending_verify_toggles"] = _pending_verify

st.title("🎮 Game Glitch Investigator")
st.caption("An AI-generated guessing game. Something is off.")


def _extract_fix_mode(message: str | None, default: str | None = None) -> str | None:
    if not message:
        return default
    for mode in ("Source Pattern Patch", "Source Patch", "Toggle Repair"):
        if f"Fix mode: {mode}" in message or f"(Fix mode: {mode})" in message:
            return mode
    return default


def _record_applied_fix(toggle_key: str | None, bug_name: str | None, fix_mode: str | None = None):
    """Append an applied fix entry for UI history."""
    if not toggle_key:
        return
    fixes = list(st.session_state.get("applied_fixes", []))
    for fix in fixes:
        if fix.get("toggle_key") == toggle_key:
            fix["bug_name"] = bug_name or toggle_key
            if fix_mode:
                fix["fix_mode"] = fix_mode
            st.session_state["applied_fixes"] = fixes
            break
    else:
        fixes.append({
            "toggle_key": toggle_key,
            "bug_name": bug_name or toggle_key,
            "fix_mode": fix_mode,
        })
        st.session_state["applied_fixes"] = fixes
    if toggle_key == "secret_reset_bug":
        # Record the latest snapshot version seen at fix time; verification requires a newer one.
        st.session_state["secret_reset_fix_snapshot_version"] = int(
            st.session_state.get("secret_reset_snapshot_version", 0)
        )

st.sidebar.header("Settings")

show_debug_info = st.sidebar.toggle("Show Developer Debug Info", value=False)

difficulty = st.sidebar.selectbox(
    "Difficulty",
    ["Easy", "Normal", "Hard"],
    index=1,
)

st.sidebar.subheader("Bug Sandbox")

def _bug_label(name: str, active: bool) -> str:
    indicator = "🔴" if active else "🟢"
    status = "Active" if active else "Fixed"
    return f"{indicator} {name} ({status})"

reversed_hint_bug = st.sidebar.toggle(
    _bug_label("Reversed hint bug", bool(st.session_state.get("reversed_hint_bug", False))),
    value=False, key="reversed_hint_bug"
)
extra_attempt_bug = st.sidebar.toggle(
    _bug_label("Extra attempt bug", bool(st.session_state.get("extra_attempt_bug", False))),
    value=False, key="extra_attempt_bug"
)
difficulty_range_bug = st.sidebar.toggle(
    _bug_label("Difficulty range bug", bool(st.session_state.get("difficulty_range_bug", False))),
    value=False, key="difficulty_range_bug"
)
secret_reset_bug = st.sidebar.toggle(
    _bug_label("Secret reset bug", bool(st.session_state.get("secret_reset_bug", False))),
    value=False, key="secret_reset_bug"
)
invalid_input_history_bug = st.sidebar.toggle(
    _bug_label("Invalid input history bug", bool(st.session_state.get("invalid_input_history_bug", False))),
    value=False, key="invalid_input_history_bug"
)

bug_flags = {
    "reversed_hint_bug": reversed_hint_bug,
    "extra_attempt_bug": extra_attempt_bug,
    "difficulty_range_bug": difficulty_range_bug,
    "secret_reset_bug": secret_reset_bug,
    "invalid_input_history_bug": invalid_input_history_bug,
    "score_bug": False,
}

attempt_limit = get_attempt_limit_for_difficulty(difficulty)

low, high = get_range_for_difficulty(difficulty, bug_flags=bug_flags)

st.sidebar.caption(f"Range: {low} to {high}")
st.sidebar.caption(f"Attempts allowed: {attempt_limit}")

if "secret" not in st.session_state:
    st.session_state.secret = random.randint(low, high)

if "last_difficulty" not in st.session_state:
    st.session_state.last_difficulty = difficulty



if "attempts" not in st.session_state:
    # FIX: Corrected attempt off-by-one.
    st.session_state.attempts = 0

if "score" not in st.session_state:
    st.session_state.score = 0

if "status" not in st.session_state:
    st.session_state.status = "playing"

if "history" not in st.session_state:
    st.session_state.history = []

if st.session_state.last_difficulty != difficulty:
    before_change_state = {
        "secret": st.session_state.secret,
        "attempts": st.session_state.attempts,
        "history": list(st.session_state.history),
        "status": st.session_state.status,
        "last_difficulty": st.session_state.last_difficulty,
    }

    if not bug_flags["secret_reset_bug"]:
        st.session_state.secret = random.randint(low, high)
        st.session_state.attempts = 0
        st.session_state.status = "playing"
        st.session_state.history = []
        st.info("Difficulty changed. Game state reset.")
    else:
        st.warning(
            f"Secret reset bug is active: difficulty changed from "
            f"{before_change_state['last_difficulty']} to {difficulty}, but the old secret "
            f"({before_change_state['secret']}) was intentionally preserved along with "
            "attempts and history."
        )

    st.session_state.last_difficulty = difficulty
    st.session_state.secret_reset_before_state = before_change_state
    st.session_state.secret_reset_after_state = {
        "secret": st.session_state.secret,
        "attempts": st.session_state.attempts,
        "history": list(st.session_state.history),
        "status": st.session_state.status,
        "last_difficulty": st.session_state.last_difficulty,
    }
    st.session_state["secret_reset_snapshot_version"] = int(
        st.session_state.get("secret_reset_snapshot_version", 0)
    ) + 1

if "pending_verify_toggles" in st.session_state:
    _verify_map = dict(st.session_state.get("applied_fix_verify_by_toggle", {}))
    _remaining_pending_verify = []
    for _toggle in dict.fromkeys(st.session_state.pop("pending_verify_toggles") or []):
        _snapshot_is_fresh = True
        if _toggle == "secret_reset_bug":
            _before = st.session_state.get("secret_reset_before_state")
            _after = st.session_state.get("secret_reset_after_state")
            _snapshot_version = int(st.session_state.get("secret_reset_snapshot_version", 0))
            _fix_snapshot_version = int(st.session_state.get("secret_reset_fix_snapshot_version", 0))
            _snapshot_is_fresh = (
                isinstance(_before, dict)
                and isinstance(_after, dict)
                and _snapshot_version > _fix_snapshot_version
            )
        _verify_flags = {
            "reversed_hint_bug": bool(st.session_state.get("reversed_hint_bug", False)),
            "extra_attempt_bug": bool(st.session_state.get("extra_attempt_bug", False)),
            "difficulty_range_bug": bool(st.session_state.get("difficulty_range_bug", False)),
            "secret_reset_bug": bool(st.session_state.get("secret_reset_bug", False)),
            "invalid_input_history_bug": bool(st.session_state.get("invalid_input_history_bug", False)),
            "score_bug": False,
            "before_state": st.session_state.get("secret_reset_before_state"),
            "after_state": st.session_state.get("secret_reset_after_state"),
            "require_fresh_snapshot": _toggle == "secret_reset_bug",
            "snapshot_is_fresh": _snapshot_is_fresh,
        }
        _v_ok, _v_msg = verify_bug_removed(_toggle, _verify_flags)
        _verify_map[_toggle] = {
            "ok": _v_ok,
            "msg": _v_msg,
        }
        if _toggle == "secret_reset_bug" and _v_ok is None:
            _remaining_pending_verify.append(_toggle)
    st.session_state["applied_fix_verify_by_toggle"] = _verify_map
    if _remaining_pending_verify:
        st.session_state["pending_verify_toggles"] = _remaining_pending_verify

st.subheader("Make a guess")

pending_hint_message = st.session_state.pop("pending_hint_message", None)
if pending_hint_message:
    st.warning(pending_hint_message)

st.info(
    # FIX: Synced displayed range with difficulty.
    f"Guess a number between {low} and {high}. "
    f"Attempts left: {attempt_limit - st.session_state.attempts}"
)

if show_debug_info:
    with st.expander("Developer Debug Info"):
        st.write("Secret:", st.session_state.secret)
        st.write("Attempts:", st.session_state.attempts)
        st.write("Score:", st.session_state.score)
        st.write("Difficulty:", difficulty)
        st.write("History:", st.session_state.history)

raw_guess = st.text_input(
    "Enter your guess:",
    key=f"guess_input_{difficulty}"
)

col1, col2, col3 = st.columns(3)
with col1:
    submit = st.button("Submit Guess 🚀")
with col2:
    new_game = st.button("New Game 🔁")
with col3:
    show_hint = st.checkbox("Show hint", value=True)

if new_game:
    # Always reset on new game to keep the sandbox playable.
    st.session_state.attempts = 0
    st.session_state.secret = random.randint(low, high)
    st.session_state.status = "playing"
    st.session_state.history = []
    st.success("New game started.")
    st.rerun()

if st.session_state.status != "playing":
    if st.session_state.status == "won":
        st.success("You already won. Start a new game to play again.")
    else:
        st.error("Game over. Start a new game to try again.")
    st.stop()

if submit:
    ok, guess_int, err = parse_guess(raw_guess, low, high, bug_flags=bug_flags)
    state_changed = False

    if not ok:
        # FIX: Sandbox bug branch intentionally accepts invalid guesses as attempts.
        if bug_flags.get("invalid_input_history_bug"):
            st.session_state.attempts += 1
            state_changed = True
            st.session_state.history.append(
                history_entry_for_guess(raw_guess, guess_int, ok=False, bug_flags=bug_flags)
            )
            st.warning(
                "Sandbox bug active: invalid guess was incorrectly accepted as an attempt."
            )
            if should_end_game(st.session_state.attempts, attempt_limit, bug_flags=bug_flags):
                st.session_state.status = "lost"
                st.error(
                    f"Out of attempts! "
                    f"The secret was {st.session_state.secret}. "
                    f"Score: {st.session_state.score}"
                )
        else:
            st.error(err)
    else:
        # FIX: Count attempts only on valid guesses.
        st.session_state.attempts += 1
        state_changed = True
        st.session_state.history.append(
            history_entry_for_guess(raw_guess, guess_int, ok=True, bug_flags=bug_flags)
        )

        # FIX: Removed secret type conversion.
        outcome, message = check_guess(
            guess_int,
            st.session_state.secret,
            include_hint=True,
            bug_flags=bug_flags,
        )

        if show_hint:
            st.session_state.pending_hint_message = message

        st.session_state.score = update_score_with_flags(
            current_score=st.session_state.score,
            outcome=outcome,
            attempt_number=st.session_state.attempts,
            bug_flags=bug_flags,
        )

        if outcome == "Win":
            st.balloons()
            st.session_state.status = "won"
            st.success(
                f"You won! The secret was {st.session_state.secret}. "
                f"Final score: {st.session_state.score}"
            )
        else:
            if should_end_game(st.session_state.attempts, attempt_limit, bug_flags=bug_flags):
                st.session_state.status = "lost"
                st.error(
                    f"Out of attempts! "
                    f"The secret was {st.session_state.secret}. "
                    f"Score: {st.session_state.score}"
                )

    if state_changed:
        st.rerun()

st.divider()

st.subheader("🧠 DebugMate Assistant")
active_analysis = analyze_active_bug_config(bug_flags)
st.write(f"**Likely active bug:** {active_analysis['likely_bug']}")
st.write(f"**Cause:** {active_analysis['likely_cause']}")
if active_analysis["active_count"] > 0:
    st.write("**Enabled bug toggles:**")
    for bug_name in active_analysis["active_bugs"]:
        st.write(f"- {bug_name}")

st.divider()

st.subheader("🛠️ DebugMate Auto-Fix")
st.caption("Analyze a bug, preview a safe patch, and apply it automatically.")

if "applied_fixes" in st.session_state and st.session_state.applied_fixes:
    _applied_fixes = st.session_state.applied_fixes
    st.success("✅ Last fixes applied")
    _verify_map = st.session_state.get("applied_fix_verify_by_toggle", {})
    for _idx, _fix in enumerate(reversed(_applied_fixes), start=1):
        _fixed_key = _fix.get("toggle_key")
        _fixed_name = _fix.get("bug_name", _fixed_key)
        _fix_mode = _fix.get("fix_mode")
        with st.expander(f"Fix {_idx}: {_fixed_name}", expanded=(_idx == 1)):
            st.markdown(f"**Bug:** {_fixed_name}")
            if _fix_mode:
                st.markdown(f"**Fix mode:** {_fix_mode}")
            _ba = BUG_BEFORE_AFTER.get(_fixed_key)
            if _ba:
                st.markdown(f"**Before:** {_ba['before']}")
                st.markdown(f"**After:** {_ba['after']}")
            _v = _verify_map.get(_fixed_key)
            if _v:
                if _v.get("ok") is True:
                    st.success(f"🔍 Auto-verify: {_v.get('msg')}")
                elif _v.get("ok") is None:
                    st.info(f"🔍 Auto-verify: {_v.get('msg')}")
                else:
                    st.warning(f"🔍 Auto-verify: {_v.get('msg')}")
            else:
                st.caption("Auto-verify pending for this fix.")

auto_bug = st.text_area(
    "Describe the bug to fix:",
    placeholder="Example: Hard and Normal difficulty ranges are backwards."
)

if st.button("Preview Fix"):
    bug_lines = split_bug_description_lines(auto_bug)
    if len(bug_lines) <= 1:
        single_text = bug_lines[0] if bug_lines else auto_bug
        multi_detected = analyze_multi_bug_with_context(single_text, bug_flags)
        multi_patches = generate_patches_for_categories([d.get("safe_category", "") for d in multi_detected])
        if len(multi_patches) > 1:
            st.session_state.multi_detected = multi_detected
            st.session_state.multi_patches = multi_patches
            st.session_state.pop("patch", None)
            st.session_state.pop("patch_detected", None)
            st.session_state.pop("line_level_fixes", None)
            st.session_state.pop("line_fix_results", None)
        else:
            detected = analyze_bug_with_context(single_text, bug_flags)
            patch = generate_patch_from_analysis(detected, single_text)
            st.session_state.patch = patch
            st.session_state.patch_detected = detected
            st.session_state.pop("line_level_fixes", None)
            st.session_state.pop("multi_detected", None)
            st.session_state.pop("multi_patches", None)
            st.session_state.pop("multi_fix_results", None)
            st.session_state.pop("multi_verify_results", None)
    else:
        line_analyses = analyze_bug_lines_with_context(auto_bug, bug_flags)
        line_fixes = generate_patches_for_bug_lines(line_analyses)
        st.session_state.line_level_fixes = line_fixes
        st.session_state.pop("patch", None)
        st.session_state.pop("patch_detected", None)
        st.session_state.pop("multi_detected", None)
        st.session_state.pop("multi_patches", None)
        st.session_state.pop("multi_fix_results", None)
        st.session_state.pop("multi_verify_results", None)

    st.session_state.pop("multi_fix_results", None)
    st.session_state.pop("multi_verify_results", None)
    st.session_state.pop("line_fix_results", None)

if "patch" in st.session_state:
    patch = st.session_state.patch
    detected = st.session_state.get("patch_detected")

    if detected:
        st.write(f"**Detected likely bug:** {detected['likely_bug']}")
        st.write(f"**Detection confidence:** {detected['confidence']:.0%}")
        reliability_msg = get_reliability_message(float(detected["confidence"]))
        st.write(f"**Reliability:** {reliability_msg}")

    st.write(f"**Bug:** {patch['bug']}")
    st.write(f"**Target file:** {patch['target_file']}")
    st.write(f"**Confidence:** {patch['confidence']}")

    _preview_ba = BUG_BEFORE_AFTER.get(
        {v: k for k, v in {
            "difficulty ranges reversed": "difficulty_range_bug",
            "incorrect high/low hint logic": "reversed_hint_bug",
            "extra attempt allowed after limit": "extra_attempt_bug",
            "invalid guesses handled incorrectly": "invalid_input_history_bug",
            "difficulty change does not reset secret": "secret_reset_bug",
        }.items()}.get((detected.get("safe_category") or "").strip().lower() if detected else "", "")
    )
    if _preview_ba:
        with st.expander("Before vs After"):
            st.markdown(f"**Before:** {_preview_ba['before']}")
            st.markdown(f"**After:** {_preview_ba['after']}")

    detected_confidence = float((detected or {}).get("confidence", 0.0))
    low_reliability = detected_confidence < 0.65

    if patch["confidence"] == "Low" or low_reliability:
        st.warning("Low-confidence fix. Manual review required.")
    else:
        st.code(patch["old"] or "", language="python")
        st.write("⬇️ Replacement")
        st.code(patch["new"] or "", language="python")

        category_to_toggle = {
            "difficulty ranges reversed": "difficulty_range_bug",
            "incorrect high/low hint logic": "reversed_hint_bug",
            "extra attempt allowed after limit": "extra_attempt_bug",
            "invalid guesses handled incorrectly": "invalid_input_history_bug",
            "difficulty change does not reset secret": "secret_reset_bug",
        }

        detected_category = ""
        if detected:
            detected_category = (detected.get("safe_category") or "").strip().lower()
        toggle_key = category_to_toggle.get(detected_category)

        if st.button("Apply Safe Fix", disabled=low_reliability):
            ok, msg = apply_safe_patch(
                patch["target_file"],
                patch["old"],
                patch["new"],
            )
            if ok:
                fix_mode = _extract_fix_mode(msg, "Source Patch")
                st.success(msg)
                st.caption(f"Fix mode used: {fix_mode}")
                if toggle_key:
                    st.session_state["pending_disable_toggle"] = toggle_key
                    _record_applied_fix(toggle_key, patch["bug"], fix_mode)
                    st.rerun()
            else:
                # In sandbox mode, bugs are often injected by toggles rather than file edits.
                if msg.startswith("Expected code pattern not found") and toggle_key and st.session_state.get(toggle_key, False):
                    st.session_state["pending_disable_toggle"] = toggle_key
                    _record_applied_fix(toggle_key, patch["bug"], "Toggle Repair")
                    st.success(
                        "Source patch pattern was not found in the file. "
                        "The bug was still fixed through sandbox toggle repair by disabling the active bug toggle."
                    )
                    st.caption("Fix mode used: Toggle Repair")
                    st.rerun()
                else:
                    st.error(msg)

        if st.button("Verify Fix"):
            category_to_toggle = {
                "difficulty ranges reversed": "difficulty_range_bug",
                "incorrect high/low hint logic": "reversed_hint_bug",
                "extra attempt allowed after limit": "extra_attempt_bug",
                "invalid guesses handled incorrectly": "invalid_input_history_bug",
                "difficulty change does not reset secret": "secret_reset_bug",
            }

            detected_category = ""
            if detected:
                detected_category = (detected.get("safe_category") or "").strip().lower()
            toggle_key = category_to_toggle.get(detected_category)

            if not toggle_key:
                st.warning("Verification is only available for recognized sandbox bug types.")
            else:
                _snapshot_is_fresh = True
                if toggle_key == "secret_reset_bug":
                    _before = st.session_state.get("secret_reset_before_state")
                    _after = st.session_state.get("secret_reset_after_state")
                    _snapshot_version = int(st.session_state.get("secret_reset_snapshot_version", 0))
                    _fix_snapshot_version = int(st.session_state.get("secret_reset_fix_snapshot_version", 0))
                    _snapshot_is_fresh = (
                        isinstance(_before, dict)
                        and isinstance(_after, dict)
                        and _snapshot_version > _fix_snapshot_version
                    )
                current_flags = {
                    "reversed_hint_bug": bool(st.session_state.get("reversed_hint_bug", False)),
                    "extra_attempt_bug": bool(st.session_state.get("extra_attempt_bug", False)),
                    "difficulty_range_bug": bool(st.session_state.get("difficulty_range_bug", False)),
                    "secret_reset_bug": bool(st.session_state.get("secret_reset_bug", False)),
                    "invalid_input_history_bug": bool(st.session_state.get("invalid_input_history_bug", False)),
                    "score_bug": False,
                    "before_state": st.session_state.get("secret_reset_before_state"),
                    "after_state": st.session_state.get("secret_reset_after_state"),
                    "require_fresh_snapshot": toggle_key == "secret_reset_bug",
                    "snapshot_is_fresh": _snapshot_is_fresh,
                }
                verified, verify_msg = verify_bug_removed(toggle_key, current_flags)
                if verified is True:
                    st.success(f"Verify Fix: {verify_msg}")
                elif verified is None:
                    st.info(f"Verify Fix: {verify_msg}")
                else:
                    st.error(f"Verify Fix: {verify_msg}")

_CATEGORY_TO_TOGGLE = {
    "difficulty ranges reversed": "difficulty_range_bug",
    "incorrect high/low hint logic": "reversed_hint_bug",
    "extra attempt allowed after limit": "extra_attempt_bug",
    "invalid guesses handled incorrectly": "invalid_input_history_bug",
    "difficulty change does not reset secret": "secret_reset_bug",
}

if "line_level_fixes" in st.session_state and len(st.session_state.line_level_fixes) > 1:
    _line_fixes = st.session_state.line_level_fixes

    st.divider()
    st.subheader(f"🧩 Multi-Line Auto-Fix — {len(_line_fixes)} lines analyzed")

    for _i, _item in enumerate(_line_fixes, start=1):
        _line = _item.get("line", "")
        _analysis = _item.get("analysis", {})
        _patch = _item.get("patch", {})
        with st.expander(f"Line {_i}: {_analysis.get('likely_bug', 'Unknown')}", expanded=True):
            st.write(f"**Input line:** {_line}")
            st.write(f"**Cause:** {_analysis.get('likely_cause', 'Unknown')}" )
            st.write(f"**Confidence:** {_analysis.get('confidence', 0.0):.0%}")
            st.write(f"**Target file:** {_patch.get('target_file')}")
            st.write(f"**Patch confidence:** {_patch.get('confidence')}")
            if _patch.get("old"):
                st.code(_patch["old"], language="python")
                st.write("⬇️ Replacement")
                st.code(_patch["new"], language="python")
            else:
                st.info("No safe patch preview available for this line.")

    if "line_fix_results" in st.session_state:
        for _r in st.session_state["line_fix_results"]:
            if _r["status"] == "ok":
                st.success(f"✅ {_r['bug']}: {_r['msg']}")
            elif _r["status"] == "skipped":
                st.warning(f"⏭️ {_r['bug']}: {_r['msg']}")
            else:
                st.error(f"❌ {_r['bug']}: {_r['msg']}")

    if st.button("Apply All Safe Fixes", key="apply_all_line_fixes"):
        _results = []
        for _item in _line_fixes:
            _analysis = _item.get("analysis", {})
            _patch = _item.get("patch", {})

            _confidence = float(_analysis.get("confidence", 0.0))
            if _patch.get("bug") == "Unknown" or _patch.get("confidence") == "Low":
                _results.append({"bug": _analysis.get("likely_bug", "Unknown"), "status": "skipped", "msg": "No approved safe patch."})
                continue

            if _confidence < 0.65:
                _results.append({"bug": _analysis.get("likely_bug", "Unknown"), "status": "skipped", "msg": "Low confidence — skipped."})
                continue

            _ok, _msg = apply_safe_patch(_patch.get("target_file"), _patch.get("old"), _patch.get("new"))
            _category = (_analysis.get("safe_category") or "").strip().lower()
            _tog = _CATEGORY_TO_TOGGLE.get(_category)
            if _ok:
                _fix_mode = _extract_fix_mode(_msg, "Source Patch")
                if _tog:
                    _pending = list(st.session_state.get("pending_disable_toggles", []))
                    if _tog not in _pending:
                        _pending.append(_tog)
                    st.session_state["pending_disable_toggles"] = _pending
                    _record_applied_fix(_tog, _patch.get("bug"), _fix_mode)
                _results.append({"bug": _analysis.get("likely_bug", "Unknown"), "status": "ok", "msg": _msg})
            else:
                if _msg.startswith("Expected code pattern not found") and _tog and st.session_state.get(_tog, False):
                    _pending = list(st.session_state.get("pending_disable_toggles", []))
                    if _tog not in _pending:
                        _pending.append(_tog)
                    st.session_state["pending_disable_toggles"] = _pending
                    _record_applied_fix(_tog, _patch.get("bug"), "Toggle Repair")
                    _results.append({"bug": _analysis.get("likely_bug", "Unknown"), "status": "ok", "msg": "Source patch pattern was not found in the file. The bug was still fixed through sandbox toggle repair by disabling the active bug toggle. (Fix mode: Toggle Repair)"})
                else:
                    _results.append({"bug": _analysis.get("likely_bug", "Unknown"), "status": "error", "msg": _msg})

        st.session_state["line_fix_results"] = _results
        st.rerun()

if "multi_patches" in st.session_state and len(st.session_state.multi_patches) > 1 and not (
    "line_level_fixes" in st.session_state and len(st.session_state.line_level_fixes) > 1
):
    _multi_patches = st.session_state.multi_patches
    _multi_detected = st.session_state.get("multi_detected", [])
    _multi_pairs = list(zip(_multi_patches, _multi_detected))

    st.divider()
    st.subheader(f"🔍 Multi-Bug Analysis — {len(_multi_patches)} bugs detected")

    _selection_options = [
        f"Bug {_i}: {_mp['bug']} ({_md.get('confidence', 0):.0%})"
        for _i, (_mp, _md) in enumerate(_multi_pairs, start=1)
    ]
    _selected_labels = st.multiselect(
        "Select detected bugs to apply/verify:",
        options=_selection_options,
        key="selected_multi_bug_labels",
    )
    _selected_indices = {
        _selection_options.index(label)
        for label in _selected_labels
        if label in _selection_options
    }

    for _i, (_mp, _md) in enumerate(zip(_multi_patches, _multi_detected), start=1):
        with st.expander(f"Bug {_i}: {_mp['bug']} — Confidence: {_md.get('confidence', 0):.0%}", expanded=True):
            st.write(f"**Cause:** {_md.get('likely_cause', '')}")
            st.write(f"**Target file:** {_mp['target_file']}")
            st.write(f"**Patch confidence:** {_mp['confidence']}")
            _ba = BUG_BEFORE_AFTER.get(_CATEGORY_TO_TOGGLE.get((_md.get("safe_category") or "").strip().lower(), ""))
            if _ba:
                st.markdown(f"*Before:* {_ba['before']}  \n*After:* {_ba['after']}")
            if _mp["old"]:
                st.code(_mp["old"], language="python")
                st.write("⬇️ Replacement")
                st.code(_mp["new"], language="python")

    if "multi_fix_results" in st.session_state:
        for _r in st.session_state["multi_fix_results"]:
            if _r["status"] == "ok":
                st.success(f"✅ {_r['bug']}: {_r['msg']}")
            elif _r["status"] == "skipped":
                st.warning(f"⏭️ {_r['bug']}: {_r['msg']}")
            else:
                st.error(f"❌ {_r['bug']}: {_r['msg']}")

    if "multi_verify_results" in st.session_state:
        for _r in st.session_state["multi_verify_results"]:
            if _r["verified"] is True:
                st.success(f"🔍 {_r['bug']}: {_r['msg']}")
            elif _r["verified"] is None:
                st.info(f"🔍 {_r['bug']}: {_r['msg']}")
            else:
                st.error(f"🔍 {_r['bug']}: {_r['msg']}")

    _col_a, _col_b = st.columns(2)
    with _col_a:
        if st.button("Apply All Safe Fixes"):
            _applied = 0
            _results = []
            if not _selected_indices:
                st.warning("Select at least one detected bug to apply.")
            else:
                for _idx, (_mp, _md) in enumerate(_multi_pairs):
                    if _idx not in _selected_indices:
                        continue
                    if _mp["confidence"] != "High":
                        _results.append({"bug": _mp["bug"], "status": "skipped", "msg": "Low confidence — skipped."})
                        continue
                    _tog = _CATEGORY_TO_TOGGLE.get((_md.get("safe_category") or "").strip().lower())
                    _ok, _msg = apply_safe_patch(_mp["target_file"], _mp["old"], _mp["new"])
                    if _ok:
                        _fix_mode = _extract_fix_mode(_msg, "Source Patch")
                        if _tog:
                            _pending = list(st.session_state.get("pending_disable_toggles", []))
                            if _tog not in _pending:
                                _pending.append(_tog)
                            st.session_state["pending_disable_toggles"] = _pending
                            _record_applied_fix(_tog, _mp["bug"], _fix_mode)
                        _results.append({"bug": _mp["bug"], "status": "ok", "msg": _msg})
                        _applied += 1
                    else:
                        if _msg.startswith("Expected code pattern not found") and _tog and st.session_state.get(_tog, False):
                            _pending = list(st.session_state.get("pending_disable_toggles", []))
                            if _tog not in _pending:
                                _pending.append(_tog)
                            st.session_state["pending_disable_toggles"] = _pending
                            _record_applied_fix(_tog, _mp["bug"], "Toggle Repair")
                            _results.append({"bug": _mp["bug"], "status": "ok", "msg": "Source patch pattern was not found in the file. The bug was still fixed through sandbox toggle repair by disabling the active bug toggle. (Fix mode: Toggle Repair)"})
                            _applied += 1
                        else:
                            _results.append({"bug": _mp["bug"], "status": "error", "msg": _msg})
                st.session_state["multi_fix_results"] = _results
                st.rerun()

    with _col_b:
        if st.button("Verify All Fixes"):
            _verify_results = []
            if not _selected_indices:
                st.warning("Select at least one detected bug to verify.")
            else:
                for _idx, (_mp, _md) in enumerate(_multi_pairs):
                    if _idx not in _selected_indices:
                        continue
                    _tog = _CATEGORY_TO_TOGGLE.get((_md.get("safe_category") or "").strip().lower())
                    if not _tog:
                        _verify_results.append({"bug": _md["likely_bug"], "verified": False, "msg": "Not a recognized sandbox bug type."})
                        continue
                    _vflags = {
                        "reversed_hint_bug": bool(st.session_state.get("reversed_hint_bug", False)),
                        "extra_attempt_bug": bool(st.session_state.get("extra_attempt_bug", False)),
                        "difficulty_range_bug": bool(st.session_state.get("difficulty_range_bug", False)),
                        "secret_reset_bug": bool(st.session_state.get("secret_reset_bug", False)),
                        "invalid_input_history_bug": bool(st.session_state.get("invalid_input_history_bug", False)),
                        "score_bug": False,
                        "before_state": st.session_state.get("secret_reset_before_state"),
                        "after_state": st.session_state.get("secret_reset_after_state"),
                        "require_fresh_snapshot": _tog == "secret_reset_bug",
                        "snapshot_is_fresh": not (
                            _tog == "secret_reset_bug"
                            and (
                                not isinstance(st.session_state.get("secret_reset_before_state"), dict)
                                or not isinstance(st.session_state.get("secret_reset_after_state"), dict)
                                or int(st.session_state.get("secret_reset_snapshot_version", 0))
                                <= int(st.session_state.get("secret_reset_fix_snapshot_version", 0))
                            )
                        ),
                    }
                    _vok, _vmsg = verify_bug_removed(_tog, _vflags)
                    _verify_results.append({"bug": _md["likely_bug"], "verified": _vok, "msg": _vmsg})
                st.session_state["multi_verify_results"] = _verify_results
                st.rerun()

st.caption("Built by an AI that claims this code is production-ready.")
