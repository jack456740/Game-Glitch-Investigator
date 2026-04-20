def get_range_for_difficulty(difficulty: str, bug_flags: dict | None = None):
    """Return (low, high) inclusive range for a given difficulty."""
    bug_flags = bug_flags or {}

    # FIX: Make difficulty_range_bug intentionally swap Normal and Hard ranges.
    if bug_flags.get("difficulty_range_bug"):
        if difficulty == "Easy":
            return 1, 20
        if difficulty == "Normal":
            return 1, 100
        if difficulty == "Hard":
            return 1, 50
        return 1, 100

    if difficulty == "Easy":
        return 1, 20
    if difficulty == "Normal":
        return 1, 50
    if difficulty == "Hard":
        return 1, 100
    return 1, 100


def get_attempt_limit_for_difficulty(difficulty: str):
    """Return max attempts for the selected difficulty."""
    # FIX: Centralized attempt limits.
    if difficulty == "Easy":
        return 8
    if difficulty == "Normal":
        return 6
    if difficulty == "Hard":
        return 5
    return 8


def parse_guess(raw: str, low: int, high: int, bug_flags: dict | None = None):
    """
    Parse user input into an int guess.

    Returns: (ok: bool, guess_int: int | None, error_message: str | None)
    """
    if raw is None:
        return False, None, "Enter a guess."

    raw = str(raw).strip()
    if raw == "":
        return False, None, "Enter a guess."

    try:
        value = int(raw)
    except ValueError:
        return False, None, "Enter a whole number."

    if value < low or value > high:
        return False, None, f"Guess must be between {low} and {high}."

    return True, value, None


def check_guess(guess, secret, include_hint: bool = False, bug_flags: dict | None = None):
    bug_flags = bug_flags or {}

    if bug_flags.get("reversed_hint_bug"):
            if guess == secret:
        outcome, message = "Win", "🎉 Correct!"
    elif guess > secret:
        outcome, message = "Too High", "📉 Go LOWER!"
    else:
        outcome, message = "Too Low", "📈 Go HIGHER!"


        if include_hint:
            return outcome, message
        return outcome

    if guess == secret:
        outcome, message = "Win", "🎉 Correct!"
    elif guess > secret:
        outcome, message = "Too High", "📉 Go LOWER!"
    else:
        outcome, message = "Too Low", "📈 Go HIGHER!"

    if include_hint:
        return outcome, message
    return outcome


def update_score(current_score: int, outcome: str, attempt_number: int):
    """Update score based on outcome and attempt number."""
    if outcome == "Win":
        points = 100 - 10 * (attempt_number + 1)
        if points < 10:
            points = 10
        return current_score + points

    if outcome == "Too High":
        if attempt_number % 2 == 0:
            return current_score + 5
        return current_score - 5

    if outcome == "Too Low":
        return current_score - 5

    return current_score


def update_score_with_flags(
    current_score: int,
    outcome: str,
    attempt_number: int,
    bug_flags: dict | None = None,
):
    """Update score and optionally inject a controlled scoring bug."""
    bug_flags = bug_flags or {}

    # Controlled bug injection: scoring rules are skewed.
    if bug_flags.get("score_bug"):
        if outcome == "Win":
            return current_score + 10
        if outcome == "Too High":
            return current_score + 10
        if outcome == "Too Low":
            return current_score
        return current_score

    if outcome == "Win":
        points = 100 - 10 * (attempt_number + 1)
        if points < 10:
            points = 10
        return current_score + points

    if outcome == "Too High":
        if attempt_number % 2 == 0:
            return current_score + 5
        return current_score - 5

    if outcome == "Too Low":
        return current_score - 5

    return current_score


def should_end_game(attempts: int, attempt_limit: int, bug_flags: dict | None = None):
    """Return True if the game should end due to attempts."""
    bug_flags = bug_flags or {}

    # Controlled bug injection: allow one extra attempt.
    if bug_flags.get("extra_attempt_bug"):
        return attempts > attempt_limit

    return attempts >= attempt_limit


def history_entry_for_guess(raw_guess: str, guess_int: int | None, ok: bool, bug_flags: dict | None = None):
    """Return the history entry for a guess with optional buggy behavior."""
    bug_flags = bug_flags or {}

    if ok:
        return guess_int

    # Controlled bug injection: when bug is ON, invalid entries are accepted as raw history values.
    # When bug is OFF, invalid input should not be recorded (return None).
    if bug_flags.get("invalid_input_history_bug"):
        return raw_guess
    return None


def verify_bug_removed(bug_toggle_key: str, bug_flags: dict | None = None):
    """Return (ok, message) for whether a specific injected bug is no longer active."""
    bug_flags = bug_flags or {}

    if bug_toggle_key == "reversed_hint_bug":
        outcome, _ = check_guess(80, 50, include_hint=True, bug_flags=bug_flags)
        ok = outcome == "Too High"
        return ok, "Hint logic check passed." if ok else "Hint logic still appears reversed."

    if bug_toggle_key == "extra_attempt_bug":
        ok = should_end_game(8, 8, bug_flags=bug_flags)
        return ok, "Attempt limit check passed." if ok else "Extra attempt behavior still active."

    if bug_toggle_key == "difficulty_range_bug":
        normal = get_range_for_difficulty("Normal", bug_flags=bug_flags)
        hard = get_range_for_difficulty("Hard", bug_flags=bug_flags)
        ok = normal == (1, 50) and hard == (1, 100)
        return ok, "Difficulty range check passed." if ok else "Difficulty range behavior still incorrect."

    if bug_toggle_key == "invalid_input_history_bug":
        entry_when_on = history_entry_for_guess("abc", None, ok=False, bug_flags={"invalid_input_history_bug": True})
        entry_when_off = history_entry_for_guess("abc", None, ok=False, bug_flags={"invalid_input_history_bug": False})
        entry_current = history_entry_for_guess("abc", None, ok=False, bug_flags=bug_flags)
        if bug_flags.get("invalid_input_history_bug", False):
            ok = entry_current == "abc" and entry_when_on == "abc"
            return ok, "Invalid input history bug confirmed: invalid inputs are being recorded." if ok else "Invalid input history state inconsistent."
        else:
            ok = entry_current is None and entry_when_off is None
            return ok, "Invalid input history fix verified: invalid inputs are not recorded." if ok else "Invalid input history behavior still incorrect."

    if bug_toggle_key == "score_bug":
        bugged = update_score_with_flags(0, "Too High", 1, bug_flags={"score_bug": True})
        current = update_score_with_flags(0, "Too High", 1, bug_flags=bug_flags)
        ok = current != bugged
        return ok, "Score logic check passed." if ok else "Score bug behavior still active."

    if bug_toggle_key == "secret_reset_bug":
        before_state = bug_flags.get("before_state")
        after_state = bug_flags.get("after_state")
        require_fresh_snapshot = bool(bug_flags.get("require_fresh_snapshot", False))
        snapshot_is_fresh = bool(bug_flags.get("snapshot_is_fresh", True))

        if require_fresh_snapshot and not snapshot_is_fresh:
            return None, (
                "Secret reset verification needs a fresh difficulty change after applying the fix. "
                "Change difficulty once, then verify again."
            )

        if isinstance(before_state, dict) and isinstance(after_state, dict):
            difficulty_updated = after_state.get("last_difficulty") != before_state.get("last_difficulty")
            secret_preserved = after_state.get("secret") == before_state.get("secret")
            attempts_preserved = after_state.get("attempts") == before_state.get("attempts")
            history_preserved = after_state.get("history") == before_state.get("history")

            attempts_reset = after_state.get("attempts") == 0
            history_reset = after_state.get("history") == []
            status_reset = after_state.get("status") == "playing"
            secret_changed = after_state.get("secret") != before_state.get("secret")

            if bug_flags.get("secret_reset_bug", False):
                ok = difficulty_updated and secret_preserved and attempts_preserved and history_preserved
                if ok:
                    return True, "Secret reset bug behavior confirmed: old secret and state were preserved."
                return False, (
                    "Secret reset bug behavior not observed: expected difficulty change to preserve "
                    "secret, attempts, and history."
                )

            ok = difficulty_updated and secret_changed and attempts_reset and history_reset and status_reset
            if ok:
                return True, "Secret reset fix verified: difficulty change reset the secret and related state."
            return False, (
                "Secret reset behavior still incorrect: expected attempts=0, history=[], "
                "status='playing', a changed secret, and updated difficulty after difficulty change."
            )

        if bug_flags.get("secret_reset_bug", False):
            return False, "Secret reset bug toggle is still enabled."

        return None, (
            "Secret reset verification needs a difficulty-change snapshot. "
            "Change difficulty once, then verify again."
        )

    return False, "Unknown bug toggle for verification."
