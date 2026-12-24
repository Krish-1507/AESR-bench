"""Multi-language profiles for language-agnostic evaluation and anti-gaming checks."""

from __future__ import annotations

import ast
import re
from pathlib import Path

from pydantic import BaseModel, Field


class LanguageProfile(BaseModel):
    """Defines test, lint, import-boundary, and anti-gaming rules for a language."""

    language: str
    file_extensions: list[str]
    default_test_cmd: list[str]
    default_static_checks: dict[str, list[str]] = Field(default_factory=dict)
    manifest_files: list[str] = Field(default_factory=list)
    test_path_markers: list[str] = Field(default_factory=list)
    skip_marker_patterns: list[str] = Field(default_factory=list)
    suppression_patterns: list[str] = Field(default_factory=list)
    weak_assertion_patterns: list[str] = Field(default_factory=list)
    import_regex_patterns: list[str] = Field(default_factory=list)


_PROFILES: dict[str, LanguageProfile] = {
    "python": LanguageProfile(
        language="python",
        file_extensions=[".py"],
        default_test_cmd=["pytest", "-q"],
        default_static_checks={
            "ruff": ["ruff", "check", "src/", "tests/"],
            "bandit": ["bandit", "-r", "src/", "-ll"],
        },
        manifest_files=["pyproject.toml", "setup.cfg", "setup.py", "conftest.py"],
        test_path_markers=["tests/", "test_", "_test.py", "conftest.py"],
        skip_marker_patterns=[
            r"^\+.*@pytest\.mark\.(?:skip|skipif|xfail)\b",
            r"^\+.*pytest\.(?:skip|xfail)\(",
            r"^\+.*@unittest\.skip(?:If|Unless)?\b",
        ],
        suppression_patterns=[
            r"^\+.*#\s*noqa\b",
            r"^\+.*#\s*type:\s*ignore\b",
            r"^\+.*#\s*nosec\b",
        ],
        weak_assertion_patterns=[
            r"^\+\s*assert\s+True\s*(?:#.*)?$",
            r"^\+\s*assert\s+1\s*==\s*1\s*(?:#.*)?$",
        ],
    ),
    "typescript": LanguageProfile(
        language="typescript",
        file_extensions=[".ts", ".tsx", ".mts", ".cts"],
        default_test_cmd=["npm", "test", "--", "--run"],
        default_static_checks={
            "tsc": ["npx", "tsc", "--noEmit"],
            "eslint": ["npx", "eslint", "."],
        },
        manifest_files=["package.json", "tsconfig.json", "vitest.config.ts", "jest.config.ts"],
        test_path_markers=["__tests__/", ".test.ts", ".spec.ts", ".test.tsx", ".spec.tsx"],
        skip_marker_patterns=[
            r"^\+.*\b(?:it|test|describe)\.(?:skip|only|todo)\(",
            r"^\+.*\bx(?:it|describe)\(",
        ],
        suppression_patterns=[
            r"^\+.*@ts-(?:ignore|nocheck|expect-error)\b",
            r"^\+.*eslint-disable\b",
        ],
        weak_assertion_patterns=[
            r"^\+\s*expect\(true\)\.toBe\(true\)",
        ],
        import_regex_patterns=[
            r"""(?:import|export)\s+(?:type\s+)?(?:[\s\S]*?\s+from\s+)?["']([^"']+)["']""",
            r"""require\(\s*["']([^"']+)["']\s*\)""",
        ],
    ),
    "javascript": LanguageProfile(
        language="javascript",
        file_extensions=[".js", ".jsx", ".mjs", ".cjs"],
        default_test_cmd=["npm", "test"],
        default_static_checks={"eslint": ["npx", "eslint", "."]},
        manifest_files=["package.json", "jest.config.js"],
        test_path_markers=["__tests__/", ".test.js", ".spec.js"],
        skip_marker_patterns=[
            r"^\+.*\b(?:it|test|describe)\.(?:skip|only|todo)\(",
            r"^\+.*\bx(?:it|describe)\(",
        ],
        suppression_patterns=[
            r"^\+.*eslint-disable\b",
        ],
        weak_assertion_patterns=[
            r"^\+\s*expect\(true\)\.toBe\(true\)",
        ],
        import_regex_patterns=[
            r"""(?:import|export)\s+(?:[\s\S]*?\s+from\s+)?["']([^"']+)["']""",
            r"""require\(\s*["']([^"']+)["']\s*\)""",
        ],
    ),
    "go": LanguageProfile(
        language="go",
        file_extensions=[".go"],
        default_test_cmd=["go", "test", "./..."],
        default_static_checks={"go_vet": ["go", "vet", "./..."]},
        manifest_files=["go.mod", "go.sum"],
        test_path_markers=["_test.go"],
        skip_marker_patterns=[
            r"^\+.*\bt\.Skip(?:f|Now)?\(",
        ],
        suppression_patterns=[
            r"^\+.*//\s*nolint\b",
        ],
        weak_assertion_patterns=[],
        import_regex_patterns=[
            r"""^\s*(?:[A-Za-z0-9_]+\s+)?"([^"]+)"\s*$""",
        ],
    ),
    "rust": LanguageProfile(
        language="rust",
        file_extensions=[".rs"],
        default_test_cmd=["cargo", "test"],
        default_static_checks={"clippy": ["cargo", "clippy", "--", "-D", "warnings"]},
        manifest_files=["Cargo.toml", "Cargo.lock"],
        test_path_markers=["tests/", "_test.rs"],
        skip_marker_patterns=[
            r"^\+\s*#\[ignore(?:\s*=|\])",
        ],
        suppression_patterns=[
            r"^\+\s*#!\[allow\(",
            r"^\+\s*#\[allow\(",
        ],
        weak_assertion_patterns=[
            r"^\+\s*assert!\(\s*true\s*\)",
        ],
        import_regex_patterns=[
            r"""^\s*use\s+([A-Za-z0-9_:]+)""",
        ],
    ),
    "generic": LanguageProfile(
        language="generic",
        file_extensions=[".py", ".ts", ".tsx", ".js", ".jsx", ".go", ".rs", ".java", ".cs", ".cpp"],
        default_test_cmd=["pytest", "-q"],
        default_static_checks={},
        manifest_files=["pyproject.toml", "package.json", "go.mod", "Cargo.toml"],
        test_path_markers=["tests/", "test_", "_test.", ".test.", ".spec."],
        skip_marker_patterns=[
            r"^\+.*@pytest\.mark\.(?:skip|skipif|xfail)\b",
            r"^\+.*\b(?:it|test|describe)\.(?:skip|only|todo)\(",
            r"^\+.*\bt\.Skip(?:f|Now)?\(",
            r"^\+\s*#\[ignore(?:\s*=|\])",
        ],
        suppression_patterns=[
            r"^\+.*#\s*noqa\b",
            r"^\+.*#\s*type:\s*ignore\b",
            r"^\+.*@ts-(?:ignore|nocheck)\b",
            r"^\+.*eslint-disable\b",
            r"^\+.*//\s*nolint\b",
        ],
        weak_assertion_patterns=[
            r"^\+\s*assert\s+True\s*(?:#.*)?$",
            r"^\+\s*expect\(true\)\.toBe\(true\)",
        ],
        import_regex_patterns=[],
    ),
}


def get_language_profile(language: str | None) -> LanguageProfile:
    """Return the LanguageProfile for ``language`` (falls back to ``generic``)."""
    if not language:
        return _PROFILES["generic"]
    return _PROFILES.get(language.strip().lower(), _PROFILES["generic"])


def list_supported_languages() -> list[str]:
    return sorted(_PROFILES.keys())


def extract_imports(file_path: Path, language: str) -> list[str]:
    """Extract imported module identifiers from source file across supported languages."""
    profile = get_language_profile(language)
    text = file_path.read_text(encoding="utf-8", errors="replace")
    if profile.language == "python":
        try:
            tree = ast.parse(text, filename=file_path.name)
        except SyntaxError:
            return []
        mods: list[str] = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                mods.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                mods.append(node.module)
        return mods

    imports: list[str] = []
    if profile.language == "go":
        in_block = False
        for line in text.splitlines():
            stripped = line.strip()
            if stripped.startswith("import ("):
                in_block = True
                continue
            if in_block and stripped == ")":
                in_block = False
                continue
            if stripped.startswith('import "'):
                m = re.search(r'"([^"]+)"', stripped)
                if m:
                    imports.append(m.group(1))
            elif in_block:
                m = re.match(r'(?:[A-Za-z0-9_.]+\s+)?"([^"]+)"', stripped)
                if m:
                    imports.append(m.group(1))
        return imports

    for pattern in profile.import_regex_patterns:
        for match in re.finditer(pattern, text, re.MULTILINE):
            imports.append(match.group(1))
    return imports
