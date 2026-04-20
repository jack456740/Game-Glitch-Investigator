from pathlib import Path
import re
import shutil

from patch_generator import PATCH_TEMPLATES


APPROVED_PATCHES = {
    (template.target_file, template.old_text_pattern, template.new_replacement_text)
    for templates in PATCH_TEMPLATES.values()
    for template in templates
}

APPROVED_PATCH_ALTERNATES = {}
for templates in PATCH_TEMPLATES.values():
    for template in templates:
        key = (template.target_file, template.old_text_pattern, template.new_replacement_text)
        alternates = list(template.alternate_old_text_patterns)
        for sibling in templates:
            if sibling is template:
                continue
            if (
                sibling.target_file == template.target_file
                and sibling.new_replacement_text == template.new_replacement_text
            ):
                alternates.append(sibling.old_text_pattern)
                alternates.extend(sibling.alternate_old_text_patterns)
        # Preserve order while removing duplicates.
        APPROVED_PATCH_ALTERNATES[key] = tuple(dict.fromkeys(alternates))

PROJECT_ROOT = Path(__file__).resolve().parent


def _find_normalized_span(content: str, pattern: str):
    stripped = (pattern or "").strip()
    if not stripped:
        return None

    parts = [re.escape(part) for part in re.split(r"\s+", stripped) if part]
    if not parts:
        return None

    regex = re.compile(r"\s+".join(parts), re.MULTILINE | re.DOTALL)
    return regex.search(content)


def _apply_with_first_match(content: str, candidate_patterns: tuple[str, ...], new: str):
    for pattern in candidate_patterns:
        if pattern and pattern in content:
            updated = content.replace(pattern, new, 1)
            return updated, "Source Patch"

    for pattern in candidate_patterns:
        match = _find_normalized_span(content, pattern)
        if match:
            updated = content[:match.start()] + new + content[match.end():]
            return updated, "Source Pattern Patch"

    return None, None


def apply_safe_patch(target_file: str, old: str, new: str):
    candidate = Path(target_file)
    path = candidate if candidate.is_absolute() else (PROJECT_ROOT / candidate)
    resolved_path = path.resolve()
    key = (candidate.name, old, new)

    if key not in APPROVED_PATCHES:
        return False, "Patch is not approved."

    if not resolved_path.exists():
        return False, f"Target file not found. Resolved path: {resolved_path}"

    content = resolved_path.read_text(encoding="utf-8")

    alternates = APPROVED_PATCH_ALTERNATES.get(key, ())
    candidate_patterns = (old, *alternates)
    updated, mode = _apply_with_first_match(content, candidate_patterns, new)
    if updated is None:
        return False, "Expected code pattern not found."

    backup = resolved_path.with_suffix(resolved_path.suffix + ".bak")
    shutil.copy(resolved_path, backup)
    resolved_path.write_text(updated, encoding="utf-8")

    return True, (
        f"Patch applied successfully to {resolved_path}. "
        f"Backup created at {backup.name}. "
        f"Fix mode: {mode}."
    )
