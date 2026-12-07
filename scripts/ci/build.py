"""
Build all distributions from a source snapshot and test their isolated installation.
"""

from __future__ import annotations

import json
import logging
import re
import shutil
import sys
import tarfile
import tempfile
import tomllib
from pathlib import Path

from cattrs import unstructure

from scripts import env
from scripts.ci.common import PACKAGES, ROOT, Provenance, read_provenance, repository_name, run
from scripts.ci.exceptions import AutomationError

LOGGER = logging.getLogger(__name__)


def versioned_manifest(text: str, version: str) -> str:
    """
    Update staged package versions and exact sibling pins while preserving other text.

    Args:
        text (str): One package's pyproject.toml contents.
        version (str): Validated release version.

    Returns:
        str: Parseable TOML with the selected package version and matching siblings.

    Raises:
        AutomationError: The manifest does not have exactly one project version.
    """
    updated, count = re.subn(r'(?m)^version = "[^"]+"$', f'version = "{version}"', text)
    if count != 1:
        raise AutomationError("Expected exactly one package version")
    for package in PACKAGES:
        updated = re.sub(rf'"{re.escape(package)}==[^"\s]+"', f'"{package}=={version}"', updated)
    tomllib.loads(updated)
    return updated


def check_tag(root: Path, tag: str, revision: str) -> None:
    """
    Require a trusted annotated tag pointing at the checked-out commit.

    Args:
        root (Path): Source checkout containing the tag and committed verification key.
        tag (str): Exact v-prefixed tag.
        revision (str): Expected full source commit.

    Returns:
        None: Rejects lightweight, unsigned, foreign-signer, or mismatched tags.

    Raises:
        AutomationError: The tag does not satisfy the release trust contract.
    """
    if run(["git", "cat-file", "-t", f"refs/tags/{tag}"], cwd=root).strip() != "tag":
        raise AutomationError("Release tags must be signed annotated tags")
    if run(["git", "rev-parse", f"refs/tags/{tag}^{{commit}}"], cwd=root).strip() != revision:
        raise AutomationError("Release tag does not identify this source commit")
    with tempfile.TemporaryDirectory(prefix="kinship-tag-") as temporary:
        keyring = Path(temporary)
        keyring.chmod(0o700)
        child = dict(env, GNUPGHOME=str(keyring))
        run(["gpg", "--batch", "--import", str(root / ".config/signing/git-tag.asc")], cwd=root, environment=child)
        run(["git", "verify-tag", f"refs/tags/{tag}"], cwd=root, environment=child)


def build(output: Path, repository: str, tag: str = "", root: Path = ROOT) -> Provenance:
    """
    Build six deliverables and provenance without altering the working checkout.

    Args:
        output (Path): Empty or absent destination beneath ignored runtime storage.
        repository (str): Explicit public owner/name for provenance.
        tag (str): Signed release tag; empty builds the development manifest version.
        root (Path): Existing checkout; release builds require a clean committed tree.

    Returns:
        Provenance: Source identity and exact deliverable inventory.

    Raises:
        AutomationError: Source identity, tag, build, metadata, or installation is invalid.
    """
    LOGGER.info("Building three distributions from %s source", "tagged" if tag else "development")
    repository_name(repository)
    output = output.resolve()
    if output.exists() and any(output.iterdir()):
        raise AutomationError("Build output must be empty; use a new destination for retries")
    revision = run(["git", "rev-parse", "HEAD"], cwd=root).strip()
    epoch = int(run(["git", "show", "-s", "--format=%ct", "HEAD"], cwd=root))
    version = str(tomllib.loads((root / "pkg/kinship/pyproject.toml").read_text())["project"]["version"])
    if tag:
        version = tag.removeprefix("v")
        if re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+(?:(?:a|b|rc)[0-9]+)?", tag) is None:
            raise AutomationError("Tags must use vMAJOR.MINOR.PATCH, optionally followed by a/b/rc and a number")
        if run(["git", "status", "--porcelain"], cwd=root).strip():
            raise AutomationError("Release builds require a clean checkout")
        check_tag(root, tag, revision)
    output.mkdir(parents=True, exist_ok=True)

    # Release inputs come only from the selected immutable tree. Local development
    # builds intentionally include current source edits so hooks can validate them.
    with tempfile.TemporaryDirectory(prefix="kinship-build-") as temporary:
        staging = Path(temporary)
        if tag:
            archive = staging / "source.tar"
            run(["git", "archive", "--format=tar", "--output", str(archive), revision], cwd=root)
            with tarfile.open(archive) as source:
                source.extractall(staging, filter="data")
        else:
            shutil.copytree(root / "pkg", staging / "pkg", ignore=shutil.ignore_patterns("__pycache__", ".cache", "dist", "*.pyc"))
        for package in PACKAGES:
            folder = staging / "pkg" / package
            manifest = folder / "pyproject.toml"
            manifest.write_text(versioned_manifest(manifest.read_text(), version))
            run(
                [sys.executable, "-m", "build", "--no-isolation", "--outdir", str(output)],
                cwd=folder,
                environment=dict(env, SOURCE_DATE_EPOCH=str(epoch)),
            )
    artifacts = sorted(path.name for path in output.iterdir())
    provenance = Provenance(repository, revision, tag, version, epoch, artifacts)
    (output / "source.json").write_text(json.dumps(unstructure(provenance), indent=2, sort_keys=True) + "\n")
    read_provenance(output)
    run([sys.executable, "-m", "twine", "check", "--strict", *(str(output / name) for name in artifacts)])
    LOGGER.info("Built and checked %d package artifacts", len(artifacts))
    return provenance


def smoke(directory: Path) -> None:
    """
    Install the built wheel set into a fresh environment outside the checkout.

    Args:
        directory (Path): Build output with validated source.json.

    Returns:
        None: Runs installed archive and questionnaire validation using pinned dependencies.
    """
    source = read_provenance(directory)
    LOGGER.info("Checking isolated wheel installation")
    with tempfile.TemporaryDirectory(prefix="kinship-install-") as temporary:
        location = Path(temporary)
        run([sys.executable, "-m", "venv", str(location / "venv")])
        python = location / "venv/bin/python"
        wheels = [str(directory.resolve() / name) for name in source.artifacts if name.endswith(".whl")]
        run([str(python), "-m", "pip", "install", "--disable-pip-version-check", *wheels], cwd=location)
        run([str(location / "venv/bin/kinship"), "contracts", "check"], cwd=location)
        run([str(location / "venv/bin/kinship-questions"), "validate"], cwd=location)
        run([str(location / "venv/bin/kinship-study"), "--help"], cwd=location)
        run([str(python), "-m", "pip", "check"], cwd=location)
    LOGGER.info("Isolated wheel installation passed")
