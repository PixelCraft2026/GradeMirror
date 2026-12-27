"""Movable, file-backed B0 project views.

Only small recipe, parameter and reference files are embedded. This module uses
the standard library and does not decode photographs or import the model.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import uuid
from pathlib import Path
from typing import Any, Mapping

from .project import (
    APP_VERSION, INITIAL_REVISION_ID, PORTABLE_PROJECT_SCHEMA_VERSION,
    PROJECT_FORMAT, ProjectError, ProjectExistsError, ProjectFormatError,
    ProjectIdentityMismatch, RECIPE_FORMAT, _canonical_project_root,
    _canonical_regular_file, _copy_reference, _hash_file, _read_json,
    _read_project_manifest, _resolve_project_relative_file, _rollback_created_paths,
    _runtime_status, _safe_json_digest, _validate_runtime_inventory, _write_json,
)
from .common import writable_path


PROJECT_REVISION_FORMAT = "grademirror.project_revision"
ARTIFACT_INDEX_FORMAT = "grademirror.artifacts"
PROJECT_REVISION_FILE = f"revisions/{INITIAL_REVISION_ID}/project-revision.json"
ALGORITHM_RECIPE_FILE = f"revisions/{INITIAL_REVISION_ID}/recipe.json"
PARAMETERS_FILE = f"revisions/{INITIAL_REVISION_ID}/parameters.npz"
ARTIFACT_INDEX_FILE = f"revisions/{INITIAL_REVISION_ID}/artifacts.json"


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ProjectIdentityMismatch(message)


def _verified_file(path: Path, digest: str, byte_count: int | None = None) -> Path:
    path = _canonical_regular_file(path, label="audited delivery file")
    actual_hash, actual_bytes = _hash_file(path)
    _require(actual_hash == digest and (byte_count is None or actual_bytes == byte_count),
             f"audited file identity mismatch: {path}")
    return path


def _canonical_digest(recipe: Mapping[str, Any]) -> str:
    effective = {key: value for key, value in recipe.items()
                 if key not in {"recipe_sha256", "archive_sha256"}}
    payload = json.dumps(effective, ensure_ascii=False, sort_keys=True,
                         separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _copy_small_file(source: Path, destination: Path, expected: str, *, max_bytes: int) -> None:
    _verified_file(source, expected)
    _require(source.stat().st_size <= max_bytes, "embedded file exceeds the project size cap")
    with source.open("rb") as inp, destination.open("xb") as out:
        shutil.copyfileobj(inp, out, 1024 * 1024)
        out.flush()
        os.fsync(out.fileno())
    _verified_file(destination, expected)


def import_gm003_delivery(
    delivery_root: str | os.PathLike[str],
    project_path: str | os.PathLike[str],
    *,
    source_path: str | os.PathLike[str] | None = None,
    recovery_commit: Path | None = None,
    recovery_output: Path | None = None,
) -> dict[str, Any]:
    """The archived development import is not a public project format."""
    raise ProjectFormatError("Unsupported import. Open a saved GradeMirror project instead.")


def promote_fitted_recipe(project_path: str | os.PathLike[str],
                          recipe_dir: str | os.PathLike[str],
                          *, result_float32_sha256: str,
                          half_q16_sha256: str, _staging_root: Path | None = None,
                          _expected_parent_sha256: str | None = None) -> dict[str, Any]:
    """Publish a new pair's fitted R0 recipe as the next portable revision.

    The original metadata revision remains on disk. The project manifest is
    switched only after every small asset and its binding has been verified.
    """
    from .store import locked
    from .engine.profiles import recipe_profile, project_profile, runtime, runtimes

    root = _canonical_project_root(project_path)
    recipe_root = Path(recipe_dir).resolve(strict=True)
    result_float32_sha256 = _safe_json_digest(result_float32_sha256, "result float32")
    half_q16_sha256 = _safe_json_digest(half_q16_sha256, "half strength Q16")
    with locked(root / "project.lock"):
        manifest, forward = _read_project_manifest(root)
        if (forward or manifest["schema_version"] != "0.1.0"
                or manifest["current_revision"] != INITIAL_REVISION_ID):
            raise ProjectFormatError("project is not a new metadata-only pair")
        if _expected_parent_sha256 is not None:
            from .common import canonical_json, sha_bytes
            if sha_bytes(canonical_json(manifest)) != _expected_parent_sha256:
                raise ProjectIdentityMismatch("fit parent manifest changed")
        source = manifest["source"]
        reference = manifest["reference"]
        _verified_file(Path(source["canonical_path"]), source["byte_sha256"], source["bytes"])
        _verified_file(_resolve_project_relative_file(root, reference["relative_path"]),
                       reference["byte_sha256"], reference["bytes"])
        recipe_file = recipe_root / "recipe.json"
        parameters_file = recipe_root / "parameters.npz"
        recipe = _read_json(recipe_file)
        profile = recipe_profile(recipe)
        parent_recipe = _read_json(root / "revisions/r000001/recipe.json")
        parent_bound=project_profile(parent_recipe,manifest['extensions'].get('algorithm_contract_sha256'))
        if parent_bound['contract_sha256']!=profile['contract_sha256'] or parent_bound["id"] != profile["id"]:
            raise ProjectIdentityMismatch("fitted recipe profile differs from frozen project")
        version = profile["version"]; required = runtime(profile["id"])
        parameters_sha, _ = _hash_file(parameters_file)
        if (recipe.get("recipe_kind") != "development_image"
                or recipe.get("profile_id") != profile["id"]
                or recipe.get("source_sha256") != source["byte_sha256"]
                or recipe.get("reference_sha256") != reference["byte_sha256"]
                or recipe.get("archive_sha256") != parameters_sha
                or recipe.get("core_sha256") != profile["core_sha256"]
                or recipe.get("recipe_sha256") != _canonical_digest(recipe)):
            raise ProjectIdentityMismatch("new fitted recipe does not bind the project inputs")
        recipe_sha, _ = _hash_file(recipe_file)
        revision_id = "r000002"
        asset_root = writable_path(_staging_root) if _staging_root is not None else root
        if _staging_root is not None:
            asset_root.mkdir(exist_ok=False)
            (asset_root / "revisions").mkdir()
        revision_dir = asset_root / "revisions" / revision_id
        if revision_dir.exists() or revision_dir.is_symlink():
            raise ProjectExistsError("fitted revision already exists")
        created: list[Path] = []
        try:
            revision_dir.mkdir()
            created.append(revision_dir)
            target_recipe = revision_dir / "recipe.json"
            _copy_small_file(recipe_file, target_recipe, recipe_sha, max_bytes=256 * 1024)
            created.append(target_recipe)
            target_parameters = revision_dir / "parameters.npz"
            _copy_small_file(parameters_file, target_parameters, parameters_sha,
                             max_bytes=4 * 1024 * 1024)
            created.append(target_parameters)
            if profile["id"]=="independent-r0-p3-lld10-v1":
                from .fine_contract import validate_recipe
                validate_recipe(recipe,recipe_root/"p3.npz")
                target_p3=revision_dir/"p3.npz"
                from .engine.independent_r0_p3_lld10.profile import LIMITS
                _copy_small_file(recipe_root/"p3.npz",target_p3,recipe["p3_archive_sha256"],max_bytes=LIMITS['archive_bytes'])
                created.append(target_p3)
            artifacts_path = revision_dir / "artifacts.json"
            _write_json(artifacts_path, {
                "format": ARTIFACT_INDEX_FORMAT, "schema_version": version,
                "recipe_sha256": recipe["recipe_sha256"],
                "source_sha256": source["byte_sha256"],
                "result_float32_sha256": result_float32_sha256, "entries": [],
                "half_q16_sha256": half_q16_sha256,
            }, replace=False)
            created.append(artifacts_path)
            artifacts_sha, _ = _hash_file(artifacts_path)
            prefix = f"revisions/{revision_id}"
            revision_path = revision_dir / "project-revision.json"
            _write_json(revision_path, {
                "format": PROJECT_REVISION_FORMAT,
                "schema_version": version,
                "revision_id": revision_id, "artifact_kind": profile["artifact_kind"],
                "source_sha256": source["byte_sha256"],
                "reference_sha256": reference["byte_sha256"],
                "required_runtime": required,
                "algorithm_recipe_relative_path": f"{prefix}/recipe.json",
                "algorithm_recipe_file_sha256": recipe_sha,
                "algorithm_recipe_sha256": recipe["recipe_sha256"],
                "parameters_relative_path": f"{prefix}/parameters.npz",
                "parameters_sha256": parameters_sha,
                "artifacts_relative_path": f"{prefix}/artifacts.json",
                "artifacts_sha256": artifacts_sha,
                "created_by": {"app": "GradeMirror", "app_version": APP_VERSION},
            }, replace=False)
            created.append(revision_path)
            next_manifest = dict(manifest)
            next_manifest["schema_version"] = version
            next_manifest["current_revision"] = revision_id
            next_manifest["revisions"] = [*manifest["revisions"], revision_id]
            next_manifest["extensions"] = {**manifest["extensions"],
                                             "import_origin": "new-pair-fit"}
            _read_portable_revision(asset_root, next_manifest, revision_id)
            if _staging_root is None:
                _write_json(root / "project.json", next_manifest, replace=True)
        except Exception:
            _rollback_created_paths(created)
            raise
    if _staging_root is not None:
        return next_manifest
    return open_portable_project(root, available_runtimes=runtimes())


def _read_portable_revision(root: Path, manifest: dict[str, Any], revision_id: str) -> dict[str, Any]:
    from .engine.profiles import metadata_profile, metadata_recipe_profile
    if revision_id not in manifest["revisions"]:
        raise ProjectFormatError("portable revision is not registered")
    path = _resolve_project_relative_file(root, f"revisions/{revision_id}/project-revision.json")
    revision = _read_json(path)
    required = {
        "format", "schema_version", "revision_id", "artifact_kind", "source_sha256",
        "reference_sha256", "required_runtime", "algorithm_recipe_relative_path",
        "algorithm_recipe_file_sha256", "algorithm_recipe_sha256",
        "parameters_relative_path", "parameters_sha256", "artifacts_relative_path",
        "artifacts_sha256", "created_by",
    }
    if not isinstance(revision, dict) or set(revision) != required:
        raise ProjectFormatError("portable revision fields are invalid")
    profile = metadata_profile(revision["required_runtime"].get("id"))
    version = profile["version"]
    if manifest["schema_version"] != version:
        raise ProjectFormatError("project schema differs from revision runtime")
    if revision["format"] != PROJECT_REVISION_FORMAT or revision["schema_version"] != version:
        raise ProjectFormatError("portable revision format or schema is invalid")
    if revision["revision_id"] != revision_id or revision["artifact_kind"] != profile["artifact_kind"]:
        raise ProjectFormatError("portable revision identity is invalid")
    if revision["source_sha256"] != manifest["source"]["byte_sha256"] or revision["reference_sha256"] != manifest["reference"]["byte_sha256"]:
        raise ProjectIdentityMismatch("portable revision input binding is invalid")
    for field in ("algorithm_recipe_file_sha256", "algorithm_recipe_sha256", "parameters_sha256", "artifacts_sha256"):
        _safe_json_digest(revision[field], field)
    if revision["required_runtime"] != {"id":profile["id"],"version":profile["version"]}:
        raise ProjectFormatError("portable runtime binding is unsupported")
    paths = {
        "algorithm_recipe_relative_path": f"revisions/{revision_id}/recipe.json",
        "parameters_relative_path": f"revisions/{revision_id}/parameters.npz",
        "artifacts_relative_path": f"revisions/{revision_id}/artifacts.json",
    }
    for field, exact in paths.items():
        if revision[field] != exact:
            raise ProjectFormatError(f"portable {field} is unsafe")
    for relative, digest in (
        (revision["algorithm_recipe_relative_path"], revision["algorithm_recipe_file_sha256"]),
        (revision["parameters_relative_path"], revision["parameters_sha256"]),
        (revision["artifacts_relative_path"], revision["artifacts_sha256"]),
    ):
        file = _resolve_project_relative_file(root, relative)
        _verified_file(file, digest)
    recipe = _read_json(_resolve_project_relative_file(root, revision["algorithm_recipe_relative_path"]))
    if recipe.get("profile_id", "independent-b0-v1") != profile["id"]:
        raise ProjectIdentityMismatch("recipe profile differs from revision runtime")
    if recipe.get("recipe_sha256") != revision["algorithm_recipe_sha256"] or _canonical_digest(recipe) != recipe["recipe_sha256"]:
        raise ProjectIdentityMismatch("embedded algorithm recipe digest is invalid")
    if recipe.get("archive_sha256") != revision["parameters_sha256"] or recipe.get("source_sha256") != revision["source_sha256"] or recipe.get("reference_sha256") != revision["reference_sha256"]:
        raise ProjectIdentityMismatch("embedded algorithm recipe asset bindings are invalid")
    if profile["id"] != "independent-b0-v1" and metadata_recipe_profile(recipe)["id"] != profile["id"]:
        raise ProjectIdentityMismatch("recipe profile differs from revision runtime")
    if profile["id"]=="independent-r0-p3-lld10-v1":
        from .fine_contract import validate_recipe
        validate_recipe(recipe,_resolve_project_relative_file(root,f"revisions/{revision_id}/p3.npz"))
    index = _read_json(_resolve_project_relative_file(root, revision["artifacts_relative_path"]))
    if index.get("format") != ARTIFACT_INDEX_FORMAT or index.get("schema_version") != version or index.get("recipe_sha256") != recipe["recipe_sha256"] or index.get("source_sha256") != manifest["source"]["byte_sha256"]:
        raise ProjectIdentityMismatch("artifact index binding is invalid")
    if not isinstance(index.get("entries"), list):
        raise ProjectFormatError("artifact index entries are invalid")
    return revision


def _show_portable_project(root: Path, manifest: dict[str, Any], runtimes: dict[str, str]) -> dict[str, Any]:
    current = manifest["current_revision"]
    revision = _read_portable_revision(root, manifest, current)
    source = dict(manifest["source"])
    source_file = Path(source["canonical_path"])
    source["link_exists"] = source_file.is_file()
    source["identity_verified"] = False
    reference = dict(manifest["reference"])
    reference_file = _resolve_project_relative_file(root, reference["relative_path"])
    _verified_file(reference_file, reference["byte_sha256"], reference["bytes"])
    reference["local_path"] = str(reference_file)
    reference["integrity"] = "VERIFIED"
    runtime_status = _runtime_status(revision["required_runtime"], runtimes)
    from .retired_algorithms import is_retired
    retired=is_retired(revision["required_runtime"]["id"])
    missing = runtime_status == "MISSING" or retired
    return {"algorithm_retired":retired,
        "format": PROJECT_FORMAT, "project_id": manifest["project_id"],
        "project_path": str(root), "schema_version": manifest["schema_version"],
        "app_version": manifest["created_by"]["app_version"],
        "current_revision": current, "source": source, "reference": reference,
        "revisions": [{"revision_id": current, "registered": True, "status": "OK",
                       "schema_version": revision["schema_version"],
                       "artifact_kind": revision["artifact_kind"],
                       "required_runtime": revision["required_runtime"],
                       "runtime_status": runtime_status, "read_only": missing}],
        "status": "ALGORITHM_RETIRED" if retired else "ALGORITHM_VERSION_UNAVAILABLE" if missing else "PORTABLE_REPLAY_READY",
        "read_only": missing,
        "read_only_reason": "ALGORITHM_RETIRED" if retired else "ALGORITHM_VERSION_UNAVAILABLE" if missing else None,
        "metadata_only": False, "warnings": [],
        "profile_id": revision["required_runtime"]["id"],
    }


def open_portable_project(
    project_path: str | os.PathLike[str], *, verify_source: bool = True,
    available_runtimes: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """Verify a moved project using its own assets and linked source only.

    External historical artifact links are descriptive; replay needs none of
    their bytes or Store records. They are never promoted by filename.
    """
    root = _canonical_project_root(project_path)
    manifest, forward = _read_project_manifest(root)
    if forward or manifest["schema_version"] not in {PORTABLE_PROJECT_SCHEMA_VERSION, "0.3.0", "0.4.0", "0.5.0"}:
        raise ProjectFormatError("not a supported portable project")
    runtimes = _validate_runtime_inventory(available_runtimes)
    view = _show_portable_project(root, manifest, runtimes)
    if verify_source and not view.get("algorithm_retired"):
        source = _canonical_regular_file(manifest["source"]["canonical_path"], label="linked source")
        _verified_file(source, manifest["source"]["byte_sha256"], manifest["source"]["bytes"])
        view["source"]["identity_verified"] = True
    revision = _read_portable_revision(root, manifest, manifest["current_revision"])
    index = _read_json(_resolve_project_relative_file(root, revision["artifacts_relative_path"]))
    recipe_dir = root / "revisions" / manifest["current_revision"]
    view.update({
        "revision_id": manifest["current_revision"],
        "recipe_sha256": revision["algorithm_recipe_sha256"],
        "recipe_dir": str(recipe_dir),
        "algorithm_recipe_path": str(recipe_dir / "recipe.json"),
        "parameters_path": str(recipe_dir / "parameters.npz"),
        "reference_path": view["reference"]["local_path"],
        "source_path": view["source"]["canonical_path"],
        "artifacts": index["entries"],
        "artifacts_index_path": str(recipe_dir / "artifacts.json"),
    })
    return view
