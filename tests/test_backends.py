from __future__ import annotations

import sys
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from click.testing import CliRunner

from recastatlas import backends
from recastatlas.backends.docker import DockerBackend
from recastatlas.exceptions import BackendNotAvailableException
from recastatlas.subcommands.backends import ls


def test_missing_extras(monkeypatch):
    monkeypatch.setattr(backends, "BACKENDS", {"docker": DockerBackend()})
    for package in ("yadage", "kubernetes", "reana_client", "reana_commons"):
        monkeypatch.setitem(sys.modules, package, None)
    monkeypatch.setattr(DockerBackend, "check_backend", lambda self: True)

    result = CliRunner().invoke(ls, ["--check"])
    assert result.exit_code == 0
    statuses = {
        line.split()[0]: line.rstrip().rsplit("  ", 1)[-1]
        for line in result.output.splitlines()[1:]
    }
    assert statuses["docker"] == "OK"
    for name in ("local", "kubernetes", "reana"):
        assert statuses[name] == "NOT AVAILABLE"
    with pytest.raises(BackendNotAvailableException, match="local"):
        backends.run_sync("job", {}, "local")


def test_broken_local_dependency(monkeypatch, tmp_path):
    # An installed Yadage may itself have a missing dependency (see #160).
    monkeypatch.setattr(backends, "BACKENDS", {})
    for module in ("recastatlas.backends.local", "yadage", "yadage.steering_api"):
        monkeypatch.delitem(sys.modules, module, raising=False)
    (tmp_path / "yadage.py").write_text("raise ImportError('broken dependency')\n")
    monkeypatch.syspath_prepend(str(tmp_path))

    with pytest.raises(ImportError, match="broken dependency"):
        backends.check_backend("local")
    assert "local" not in backends.BACKENDS


def test_reuse_backend(monkeypatch):
    monkeypatch.setattr(backends, "BACKENDS", {})
    constructor = Mock()
    constructor.return_value.check_backend.return_value = True
    monkeypatch.setitem(sys.modules, "kubernetes", SimpleNamespace(__spec__=object()))
    monkeypatch.setitem(
        sys.modules,
        "recastatlas.backends.kubernetes",
        SimpleNamespace(KubernetesBackend=constructor),
    )

    assert backends.check_backend("kubernetes")
    assert backends.check_backend("kubernetes")
    constructor.assert_called_once_with()
