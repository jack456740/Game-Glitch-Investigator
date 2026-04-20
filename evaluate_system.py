from ai_debugger import analyze_bug_report, analyze_bug_with_context
from patch_generator import generate_patch_for_category
from reliability_checker import get_reliability_message


def evaluate_debugmate():
    """Run a small benchmark of known bug descriptions."""
    test_cases = [
        {
            "description": "The hint says go higher even when my guess is above the secret.",
            "expected": "Incorrect high/low hint logic",
        },
        {
            "description": "Easy and Hard seem swapped. The ranges look reversed.",
            "expected": "Difficulty ranges reversed",
        },
        {
            "description": "After reaching the attempt limit, the game still lets me guess once more.",
            "expected": "Extra attempt allowed after limit",
        },
        {
            "description": "Decimal or invalid guesses are being handled incorrectly.",
            "expected": "Invalid guesses handled incorrectly",
        },
        {
            "description": "When I switch difficulty, it does not reset the secret number.",
            "expected": "Difficulty change does not reset secret",
        },
    ]

    matches = 0
    for i, case in enumerate(test_cases, start=1):
        result = analyze_bug_report(case["description"])
        passed = result["likely_bug"] == case["expected"]
        if passed:
            matches += 1
        print(f"[{i}] expected={case['expected']}")
        print(f"    predicted={result['likely_bug']} | confidence={result['confidence']:.0%} | pass={passed}")

    score = matches / len(test_cases)
    print("\nSummary")
    print(f"Matched {matches}/{len(test_cases)} cases")
    print(f"Score: {score:.0%}")
    return score


def evaluate_sandbox_workflow():
    """Evaluate toggle-aware detection, patch preview coverage, and reliability guardrail behavior."""
    workflow_cases = [
        {
            "toggle": "reversed_hint_bug",
            "description": "Hints look reversed for higher and lower.",
            "expected_category": "incorrect high/low hint logic",
        },
        {
            "toggle": "extra_attempt_bug",
            "description": "I still get one extra try after the limit.",
            "expected_category": "extra attempt allowed after limit",
        },
        {
            "toggle": "difficulty_range_bug",
            "description": "Hard and normal ranges feel swapped.",
            "expected_category": "difficulty ranges reversed",
        },
        {
            "toggle": "secret_reset_bug",
            "description": "Changing difficulty does not reset the secret.",
            "expected_category": "difficulty change does not reset secret",
        },
        {
            "toggle": "invalid_input_history_bug",
            "description": "Invalid guesses are stored incorrectly in history.",
            "expected_category": "invalid guesses handled incorrectly",
        },
    ]

    all_toggles = {
        "reversed_hint_bug": False,
        "extra_attempt_bug": False,
        "difficulty_range_bug": False,
        "secret_reset_bug": False,
        "invalid_input_history_bug": False,
        "score_bug": False,
    }

    detected_matches = 0
    patch_matches = 0
    guardrail_checks = 0

    print("\nSandbox Workflow")
    for i, case in enumerate(workflow_cases, start=1):
        flags = dict(all_toggles)
        flags[case["toggle"]] = True

        detected = analyze_bug_with_context(case["description"], flags)
        category = detected.get("safe_category", "unknown")
        patch = generate_patch_for_category(category)
        reliability = get_reliability_message(float(detected.get("confidence", 0.0)))

        detect_pass = category == case["expected_category"]
        patch_pass = patch.get("target_file") is not None
        guardrail_pass = "Low reliability" not in reliability

        if detect_pass:
            detected_matches += 1
        if patch_pass:
            patch_matches += 1
        if guardrail_pass:
            guardrail_checks += 1

        print(f"[{i}] toggle={case['toggle']}")
        print(f"    detected={category} | expected={case['expected_category']} | pass={detect_pass}")
        print(f"    patch_target={patch.get('target_file')} | patch_confidence={patch.get('confidence')} | pass={patch_pass}")
        print(f"    reliability='{reliability}' | guardrail_pass={guardrail_pass}")

    total = len(workflow_cases)
    print("\nWorkflow Summary")
    print(f"Detection matched: {detected_matches}/{total}")
    print(f"Patch preview available: {patch_matches}/{total}")
    print(f"Reliability not-low: {guardrail_checks}/{total}")

    return {
        "detection_score": detected_matches / total,
        "patch_score": patch_matches / total,
        "guardrail_score": guardrail_checks / total,
    }


if __name__ == "__main__":
    evaluate_debugmate()
    evaluate_sandbox_workflow()
