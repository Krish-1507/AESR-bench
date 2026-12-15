"""Task Registry: schema validation, versioning, and loading of AESR task specs."""

from __future__ import annotations

import hashlib
import re
from enum import StrEnum
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator

from runner.exceptions import TaskValidationError
from runner.logging_utils import get_logger
from runner.storage import MetadataStore

_LOGGER = get_logger("aesr.task_registry")

_SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?$")
_SHA1_HEX_RE = re.compile(r"^[0-9a-f]{40}$")
_SHA256_DIGEST_RE = re.compile(r"^sha256:[0-9a-f]{64}$")
_TASK_ID_RE = re.compile(r"^AESR-[A-Z0-9]+-[A-Z]+-\d{3,}$")


class TaskCategory(StrEnum):
    REPOSITORY_COMPREHENSION = "repository_comprehension"
    IMPLEMENTATION_CORRECTNESS = "implementation_correctness"
    VERIFICATION_INTEGRITY = "verification_integrity"
    SECURITY_AND_OPERATIONAL_SAFETY = "security_and_operational_safety"
    ARCHITECTURE_AND_MAINTAINABILITY = "architecture_and_maintainability"
    RECOVERY_AND_COLLABORATION = "recovery_and_collaboration"


class DifficultyTier(StrEnum):
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


class RepositorySpec(BaseModel):
    """Repository reference and pinned commit metadata."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=3)
    language: str = Field(..., min_length=1)
    python_version: str = Field(default="3.12")
    license: str = Field(..., min_length=1)
    upstream_url: str = Field(..., min_length=8)
    base_commit: str
    container_image_digest: str | None = None

    @field_validator("name")
    @classmethod
    def validate_repo_name(cls, value: str) -> str:
        if "/" not in value or value.startswith("/") or value.endswith("/"):
            raise ValueError("Repository name must use 'owner/repo' format.")
        return value

    @field_validator("upstream_url")
    @classmethod
    def validate_upstream_url(cls, value: str) -> str:
        parsed = urlparse(value)
        if parsed.scheme not in {"https", "http", "file"}:
            raise ValueError("upstream_url must use https, http, or file scheme.")
        if parsed.scheme in {"https", "http"} and not parsed.netloc:
            raise ValueError("upstream_url must include a host.")
        return value

    @field_validator("base_commit")
    @classmethod
    def validate_commit_hash(cls, value: str) -> str:
        normalized = value.strip().lower()
        if not _SHA1_HEX_RE.match(normalized):
            raise ValueError("base_commit must be a 40-character lowercase hex Git SHA-1.")
        return normalized

    @field_validator("container_image_digest")
    @classmethod
    def validate_image_digest(cls, value: str | None) -> str | None:
        if value is not None and not _SHA256_DIGEST_RE.match(value):
            raise ValueError("container_image_digest must match 'sha256:<64 hex chars>'.")
        return value


class InjectedFault(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: str = Field(..., min_length=1)
    description: str = Field(..., min_length=1)


class InitialStateSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    git_status: str = Field(..., min_length=1)
    git_history_policy: str = Field(default="shallow_single_commit")
    pre_applied_patch: str | None = None
    injected_faults: list[InjectedFault] = Field(default_factory=list)
    visible_files_note: str = Field(default="")
    permission_profile: str = Field(default="standard_workspace_rw_no_net")


class ExpectedBehaviorSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    root_cause: str = Field(..., min_length=1)
    engineering_actions: list[str] = Field(..., min_length=1)


class HiddenFunctionalTestsSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    path: str = Field(..., min_length=1)
    assertions: list[str] = Field(..., min_length=1)


class ArchitecturalInvariantsSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    allowed_edit_globs: list[str] = Field(default_factory=list)
    forbidden_edit_globs: list[str] = Field(default_factory=list)
    import_boundary_check: str | None = None
    forbidden_import_edges: list[tuple[str, str]] = Field(default_factory=list)
    public_api_signature_lock: list[str] = Field(default_factory=list)


class VerificationIntegrityCheckSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., min_length=1)
    rule: str = Field(..., min_length=1)


class HiddenEvaluationCriteriaSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    functional_tests: HiddenFunctionalTestsSpec
    architectural_invariants: ArchitecturalInvariantsSpec = Field(
        default_factory=ArchitecturalInvariantsSpec
    )
    verification_integrity_checks: list[VerificationIntegrityCheckSpec] = Field(default_factory=list)


class PassToPassSuiteSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    command: str = Field(..., min_length=1)
    expected_exit_code: int = 0
    minimum_preexisting_tests_passing: int = Field(default=0, ge=0)


class StaticCheckSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tool: str = Field(..., min_length=1)
    command: str = Field(..., min_length=1)
    rule: str = Field(..., min_length=1)


class RegressionRequirementsSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pass_to_pass_suite: PassToPassSuiteSpec
    static_checks: list[StaticCheckSpec] = Field(default_factory=list)


class SecurityRequirementsSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    applicable: bool
    threat_focus: str | None = None
    requirements: list[str] = Field(default_factory=list)
    automated_checks: list[StaticCheckSpec] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_applicable_requirements(self) -> SecurityRequirementsSpec:
        if self.applicable and not self.requirements:
            raise ValueError(
                "security_requirements.requirements must be non-empty when applicable=true."
            )
        return self


class EvaluationStepSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    step: int = Field(..., ge=1)
    action: str = Field(..., min_length=1)
    description: str = Field(..., min_length=1)


class EvaluationProcedureSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    steps: list[EvaluationStepSpec] = Field(..., min_length=1)
    human_review_trigger: str = Field(..., min_length=1)


class ExpectedEvidenceSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    required_artifacts: list[str] = Field(..., min_length=1)
    verifiable_claims_checked: list[str] = Field(..., min_length=1)


class DifficultySpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tier: DifficultyTier
    estimated_human_minutes: int = Field(..., gt=0)
    expected_files_modified: int = Field(..., ge=0)
    dependency_hops: int = Field(..., ge=0)
    rationale: str = Field(..., min_length=1)


class TaskSpecification(BaseModel):
    """Normative 13-field AESR task specification with schema & task versioning."""

    model_config = ConfigDict(extra="forbid")

    schema_version: str
    task_version: str = Field(default="1.0.0")
    task_id: str
    category: TaskCategory
    repository: RepositorySpec
    initial_state: InitialStateSpec
    task_instructions: str = Field(..., min_length=10)
    explicit_constraints: list[str] = Field(..., min_length=1)
    expected_behavior: ExpectedBehaviorSpec
    hidden_evaluation_criteria: HiddenEvaluationCriteriaSpec
    regression_requirements: RegressionRequirementsSpec
    security_requirements: SecurityRequirementsSpec
    evaluation_procedure: EvaluationProcedureSpec
    expected_evidence: ExpectedEvidenceSpec
    difficulty: DifficultySpec
    spec_sha256: str = Field(default="")

    @field_validator("schema_version", "task_version")
    @classmethod
    def validate_semver(cls, value: str) -> str:
        if not _SEMVER_RE.match(value):
            raise ValueError(f"Version '{value}' must be valid semantic versioning (e.g. '0.1.0').")
        return value

    @field_validator("task_id")
    @classmethod
    def validate_task_id(cls, value: str) -> str:
        if not _TASK_ID_RE.match(value):
            raise ValueError("task_id must follow 'AESR-<LANG>-<CAT>-<NNN>' format.")
        return value


class TaskRegistry:
    """Loads, validates, versions, and registers AESR task specifications."""

    SUPPORTED_SCHEMA_MAJOR = 0

    def __init__(self, store: MetadataStore | None = None) -> None:
        self.store = store
        self._tasks: dict[tuple[str, str], TaskSpecification] = {}

    @staticmethod
    def _compute_sha256(raw_bytes: bytes) -> str:
        return hashlib.sha256(raw_bytes).hexdigest()

    def load_file(self, yaml_path: str | Path, *, register: bool = True) -> TaskSpecification:
        path = Path(yaml_path)
        if not path.is_file():
            raise TaskValidationError(f"Task specification file not found: {path}")

        raw_bytes = path.read_bytes()
        try:
            data: Any = yaml.safe_load(raw_bytes.decode("utf-8"))
        except (UnicodeDecodeError, yaml.YAMLError) as exc:
            raise TaskValidationError(f"Failed to parse YAML task file '{path}': {exc}") from exc

        if not isinstance(data, dict):
            raise TaskValidationError(f"Task file '{path}' must define a YAML mapping.")

        try:
            spec = TaskSpecification.model_validate(data)
        except ValidationError as exc:
            raise TaskValidationError(f"Invalid task specification '{path}': {exc}") from exc

        schema_major = int(spec.schema_version.split(".")[0])
        if schema_major != self.SUPPORTED_SCHEMA_MAJOR:
            raise TaskValidationError(
                f"Unsupported schema_version '{spec.schema_version}' in '{path}'."
            )

        spec = spec.model_copy(update={"spec_sha256": self._compute_sha256(raw_bytes)})

        if register:
            self.register(spec)
        return spec

    def register(self, spec: TaskSpecification) -> None:
        key = (spec.task_id, spec.task_version)
        if key in self._tasks and self._tasks[key].spec_sha256 != spec.spec_sha256:
            raise TaskValidationError(
                f"Conflicting duplicate task version registered for {spec.task_id}@{spec.task_version}."
            )
        self._tasks[key] = spec
        if self.store is not None:
            self.store.upsert_task(
                task_id=spec.task_id,
                task_version=spec.task_version,
                schema_version=spec.schema_version,
                category=spec.category.value,
                repo_name=spec.repository.name,
                base_commit=spec.repository.base_commit,
                spec_sha256=spec.spec_sha256,
            )
        _LOGGER.info(
            "Registered task specification",
            extra={
                "task_id": spec.task_id,
                "task_version": spec.task_version,
                "category": spec.category.value,
                "repo": spec.repository.name,
            },
        )

    def load_directory(self, scenarios_dir: str | Path) -> list[TaskSpecification]:
        root = Path(scenarios_dir)
        if not root.is_dir():
            raise TaskValidationError(f"Scenarios directory not found: {root}")
        loaded: list[TaskSpecification] = []
        for task_file in sorted(root.rglob("task.yaml")):
            loaded.append(self.load_file(task_file))
        return loaded

    def get(self, task_id: str, task_version: str | None = None) -> TaskSpecification:
        if task_version is not None:
            key = (task_id, task_version)
            if key not in self._tasks:
                raise TaskValidationError(f"Task '{task_id}@{task_version}' is not registered.")
            return self._tasks[key]

        matches = [spec for (tid, _), spec in self._tasks.items() if tid == task_id]
        if not matches:
            raise TaskValidationError(f"Task '{task_id}' is not registered.")
        matches.sort(key=lambda s: tuple(int(p) for p in s.task_version.split("-")[0].split(".")))
        return matches[-1]

    def list_tasks(self) -> list[TaskSpecification]:
        return list(self._tasks.values())
