def analyze_bug_report(description: str):
    """Return a simple bug analysis from a text description."""
    text = (description or "").strip().lower()
    steps = [
        "Identify bug keywords",
        "Match to known issue",
        "Determine cause",
        "Suggest fix",
    ]

    if not text:
        return {
            "likely_bug": "Insufficient bug details",
            "safe_category": "unknown",
            "likely_cause": "No concrete symptoms were provided.",
            "suggested_fix": "Add what happened, expected behavior, and where in the app it occurred.",
            "confidence": 0.2,
            "steps": steps,
        }

    if any(keyword in text for keyword in ["higher", "lower", "hint", "wrong hint", "too high", "too low"]):
        return {
            "likely_bug": "Incorrect high/low hint logic",
            "safe_category": "incorrect high/low hint logic",
            "likely_cause": "Comparison branches are swapped in guess evaluation.",
            "suggested_fix": "Make higher guesses say 'Too High' and lower guesses say 'Too Low'.",
            "confidence": 0.93,
            "steps": steps,
        }

    if any(keyword in text for keyword in ["range reversed", "reversed", "easy", "hard", "difficulty range"]):
        return {
            "likely_bug": "Difficulty ranges reversed",
            "safe_category": "difficulty ranges reversed",
            "likely_cause": "Easy and Hard ranges are swapped in difficulty mapping.",
            "suggested_fix": "Use Easy=1..20, Normal=1..50, Hard=1..100 consistently.",
            "confidence": 0.9,
            "steps": steps,
        }

    if any(keyword in text for keyword in ["extra attempt", "one more try", "attempt limit", "after limit", "off by one"]):
        return {
            "likely_bug": "Extra attempt allowed after limit",
            "safe_category": "extra attempt allowed after limit",
            "likely_cause": "Attempt limit check uses > instead of >=.",
            "suggested_fix": "Fail the game when attempts are greater than or equal to the limit.",
            "confidence": 0.91,
            "steps": steps,
        }

    if any(keyword in text for keyword in ["invalid", "non-numeric", "not a number", "guess parsing", "decimal guess", "out of range"]):
        return {
            "likely_bug": "Invalid guesses handled incorrectly",
            "safe_category": "invalid guesses handled incorrectly",
            "likely_cause": "Illegal guesses are not consistently rejected, or invalid entries are recorded incorrectly in history.",
            "suggested_fix": "Reject empty, non-integer, and out-of-range guesses with clear messages, and keep invalid-history handling isolated to the sandbox toggle.",
            "confidence": 0.86,
            "steps": steps,
        }

    if any(keyword in text for keyword in ["difficulty change", "change difficulty", "switch difficulty", "secret not reset"]):
        return {
            "likely_bug": "Difficulty change does not reset secret",
            "safe_category": "difficulty change does not reset secret",
            "likely_cause": "The game keeps an old secret number after difficulty selection changes.",
            "suggested_fix": "Reset secret, attempts, and history when difficulty changes.",
            "confidence": 0.89,
            "steps": steps,
        }

    return {
        "likely_bug": "General gameplay logic issue",
        "safe_category": "unknown",
        "likely_cause": "The report does not strongly match known bug patterns.",
        "suggested_fix": "Check state handling, input parsing, and guess comparison paths with debug info enabled.",
        "confidence": 0.45,
        "steps": steps,
    }


def analyze_active_bug_config(active_bugs: dict):
    """Summarize active sandbox bug toggles into a likely issue explanation."""
    bug_map = {
        "reversed_hint_bug": (
            "Incorrect high/low hint logic",
            "Guess comparison hints are intentionally reversed.",
        ),
        "extra_attempt_bug": (
            "Extra attempt allowed after limit",
            "Attempt limit check is intentionally off by one.",
        ),
        "difficulty_range_bug": (
            "Difficulty ranges reversed",
            "Normal and Hard ranges are intentionally swapped.",
        ),
        "secret_reset_bug": (
            "Difficulty change does not reset secret",
            "Changing difficulty intentionally keeps stale secret state.",
        ),
        "invalid_input_history_bug": (
            "Invalid guesses handled incorrectly",
            "Invalid input is intentionally recorded incorrectly in history.",
        ),
        "score_bug": (
            "Score bug",
            "Scoring rules are intentionally skewed.",
        ),
    }

    enabled = [key for key, value in active_bugs.items() if value]
    if not enabled:
        return {
            "likely_bug": "No injected bug active",
            "likely_cause": "All sandbox bug toggles are currently off.",
            "confidence": 0.95,
            "active_count": 0,
            "active_bugs": [],
        }

    labels = []
    details = []
    for key in enabled:
        label, cause = bug_map.get(key, (key, "Unknown injected behavior."))
        labels.append(label)
        details.append(cause)

    if len(labels) == 1:
        likely_bug = labels[0]
        likely_cause = details[0]
    else:
        likely_bug = "Multiple injected bugs active"
        likely_cause = "; ".join(details)

    return {
        "likely_bug": likely_bug,
        "likely_cause": likely_cause,
        "confidence": 0.99,
        "active_count": len(labels),
        "active_bugs": labels,
    }


def analyze_bug_with_context(description: str, active_bugs: dict):
    """Analyze bug text and use active sandbox toggles as context hints."""
    analysis = analyze_bug_report(description)

    key_to_category = {
        "reversed_hint_bug": "incorrect high/low hint logic",
        "extra_attempt_bug": "extra attempt allowed after limit",
        "difficulty_range_bug": "difficulty ranges reversed",
        "secret_reset_bug": "difficulty change does not reset secret",
        "invalid_input_history_bug": "invalid guesses handled incorrectly",
        "score_bug": "score bug",
    }

    category_to_bug = {
        "incorrect high/low hint logic": "Incorrect high/low hint logic",
        "extra attempt allowed after limit": "Extra attempt allowed after limit",
        "difficulty ranges reversed": "Difficulty ranges reversed",
        "difficulty change does not reset secret": "Difficulty change does not reset secret",
        "invalid guesses handled incorrectly": "Invalid guesses handled incorrectly",
        "score bug": "Score bug",
    }

    text = (description or "").strip().lower()
    active_keys = [key for key, value in active_bugs.items() if value]
    active_categories = [key_to_category[key] for key in active_keys if key in key_to_category]

    if analysis.get("safe_category") != "unknown":
        return analysis

    if not text:
        return analysis

    if len(active_categories) == 1:
        category = active_categories[0]
        return {
            "likely_bug": category_to_bug.get(category, "General gameplay logic issue"),
            "safe_category": category,
            "likely_cause": "Active sandbox toggle strongly suggests this bug.",
            "suggested_fix": "Preview and apply the safe fix for this bug.",
            "confidence": 0.82,
            "steps": [
                "Read user description",
                "Use active sandbox toggle context",
                "Map to likely known bug",
                "Suggest safe fix",
            ],
        }

    if "score" in text and active_bugs.get("score_bug"):
        return {
            "likely_bug": "Score bug",
            "safe_category": "score bug",
            "likely_cause": "Score bug toggle is enabled and report mentions score behavior.",
            "suggested_fix": "Disable score bug toggle or apply a score patch if available.",
            "confidence": 0.8,
            "steps": [
                "Read user description",
                "Match score keyword",
                "Use active toggle context",
                "Suggest fix path",
            ],
        }

    return analysis


def analyze_multi_bug_report(description: str) -> list:
    """Return all matching bug analyses from a text description (may be more than one)."""
    text = (description or "").strip().lower()
    steps = ["Identify bug keywords", "Match to known issues", "Determine causes", "Suggest fixes"]
    if not text:
        return []

    _CHECKS = [
        (
            ["higher", "lower", "hint", "wrong hint", "too high", "too low"],
            "Incorrect high/low hint logic",
            "incorrect high/low hint logic",
            "Comparison branches are swapped in guess evaluation.",
            "Make higher guesses say 'Too High' and lower guesses say 'Too Low'.",
            0.93,
        ),
        (
            ["range reversed", "reversed", "easy", "hard", "difficulty range"],
            "Difficulty ranges reversed",
            "difficulty ranges reversed",
            "Easy and Hard ranges are swapped in difficulty mapping.",
            "Use Easy=1..20, Normal=1..50, Hard=1..100 consistently.",
            0.9,
        ),
        (
            ["extra attempt", "one more try", "attempt limit", "after limit", "off by one"],
            "Extra attempt allowed after limit",
            "extra attempt allowed after limit",
            "Attempt limit check uses > instead of >=.",
            "Fail the game when attempts are >= the limit.",
            0.91,
        ),
        (
            ["invalid", "non-numeric", "not a number", "guess parsing", "decimal guess", "out of range"],
            "Invalid guesses handled incorrectly",
            "invalid guesses handled incorrectly",
            "Illegal guesses are not consistently rejected.",
            "Reject empty, non-integer, and out-of-range guesses.",
            0.86,
        ),
        (
            ["difficulty change", "change difficulty", "switch difficulty", "secret not reset"],
            "Difficulty change does not reset secret",
            "difficulty change does not reset secret",
            "The game keeps an old secret number after difficulty selection changes.",
            "Reset secret, attempts, and history when difficulty changes.",
            0.89,
        ),
    ]

    results = []
    for keywords, likely_bug, safe_category, likely_cause, suggested_fix, confidence in _CHECKS:
        # Stricter evidence: require at least two keyword matches for a category.
        hit_count = sum(1 for kw in keywords if kw in text)
        if hit_count < 2:
            continue

        adjusted_confidence = max(confidence, 0.88)
        if hit_count >= 3:
            adjusted_confidence = min(0.97, adjusted_confidence + 0.03)

        results.append({
            "likely_bug": likely_bug,
            "safe_category": safe_category,
            "likely_cause": likely_cause,
            "suggested_fix": suggested_fix,
            "confidence": adjusted_confidence,
            "steps": steps,
        })
    return results


def analyze_multi_bug_with_context(description: str, active_bugs: dict) -> list:
    """Analyze bug text and return all matching bugs, using active sandbox toggles as context hints."""
    results = analyze_multi_bug_report(description)

    key_to_category = {
        "reversed_hint_bug": "incorrect high/low hint logic",
        "extra_attempt_bug": "extra attempt allowed after limit",
        "difficulty_range_bug": "difficulty ranges reversed",
        "secret_reset_bug": "difficulty change does not reset secret",
        "invalid_input_history_bug": "invalid guesses handled incorrectly",
    }

    if not results:
        active_keys = [key for key, value in active_bugs.items() if value and key in key_to_category]
        # Conservative context fallback: only infer one bug when exactly one toggle is active.
        if len(active_keys) == 1:
            key = active_keys[0]
            category = key_to_category[key]
            results.append({
                "likely_bug": category.title(),
                "safe_category": category,
                "likely_cause": "Active sandbox toggle suggests this bug.",
                "suggested_fix": "Preview and apply the safe fix for this bug.",
                "confidence": 0.82,
                "steps": ["Read user description", "Use active sandbox toggle context",
                          "Map to likely known bug", "Suggest safe fix"],
            })

    return results


def split_bug_description_lines(description: str) -> list:
    """Split a free-form bug description into non-empty trimmed lines."""
    return [line.strip() for line in (description or "").splitlines() if line.strip()]


def analyze_bug_lines_with_context(description: str, active_bugs: dict) -> list:
    """Analyze each non-empty line independently and return line-level analyses."""
    lines = split_bug_description_lines(description)
    results = []
    for line in lines:
        analysis = analyze_bug_with_context(line, active_bugs)
        results.append({
            "line": line,
            "analysis": analysis,
        })
    return results
