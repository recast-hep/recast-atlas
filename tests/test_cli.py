from __future__ import annotations

import os
import shlex
import subprocess
from pathlib import Path

import pytest
from click.testing import CliRunner

from recastatlas.backends import get_shell_packtivity, run_sync_packtivity
from recastatlas.cli import recastatlas
from recastatlas.subcommands.catalogue import catalogue, create
from recastatlas.subcommands.run import run


def test_cli():
    runner = CliRunner()
    test = runner.invoke(recastatlas)
    assert "Usage:" in test.output


def test_run_hello_world(tmpdir):
    with tmpdir.as_cwd():
        runner = CliRunner()
        test = runner.invoke(
            run, ["testing/busyboxtest", "--backend", "local", "--tag", "hello"]
        )
        assert test.exit_code == 0
        assert os.path.exists("recast-hello")
        assert os.path.exists("recast-hello/world/world.txt")


def test_run_catalogue():
    runner = CliRunner()
    test = runner.invoke(catalogue, ["ls"])
    assert test.exit_code == 0


def test_catalogue_create_with_path(tmp_path, capsys):
    project = tmp_path / "worker's analysis"
    create.callback("analysis", project)
    assert (project / "recast.yml").is_file()
    assert (
        f"recast catalogue add {shlex.quote(str(project))}" in capsys.readouterr().out
    )


def test_catalogue_paths_with_spaces(tmp_path):
    runner = CliRunner()
    project = tmp_path / "ATLAS analysis"
    created = runner.invoke(catalogue, ["create", "analysis", str(project)])
    assert (
        f'eval "$(recast catalogue add {shlex.quote(str(project))})"' in created.output
    )
    other = tmp_path / "other"
    paths = f"{project}:{other}"

    added = runner.invoke(
        catalogue, ["add", str(project)], env={"RECAST_ATLAS_CATALOGUE": str(other)}
    )
    assert shlex.split(added.output) == ["export", f"RECAST_ATLAS_CATALOGUE={paths}"]
    env = {"RECAST_ATLAS_CATALOGUE": paths}
    listed = runner.invoke(catalogue, ["paths"], env=env)
    assert f"* {project}" in listed.output.splitlines()
    removed = runner.invoke(catalogue, ["rm", str(other)], env=env)
    assert shlex.split(removed.output) == [
        "export",
        f"RECAST_ATLAS_CATALOGUE={project}",
    ]


@pytest.mark.parametrize(
    "backend, action", [("local", "shell"), ("docker", "shell"), ("docker", "run")]
)
@pytest.mark.parametrize("path_type", [str, Path])
def test_packtivity_paths_with_spaces(
    tmp_path, monkeypatch, backend, action, path_type
):
    name = path_type("work directory")
    spec = {
        "spec": "my steps.yml#/hello",
        "toplevel": path_type(tmp_path / "ATLAS analysis"),
        "parameters": {},
        "data": [str(tmp_path / "input files"), str(tmp_path / "other")],
    }
    commands = []

    def record(command):
        commands.append(command)
        return b""

    monkeypatch.setattr(subprocess, "check_output", record)
    monkeypatch.setattr(subprocess, "check_call", record)
    if action == "shell":
        get_shell_packtivity(name, spec, backend)
    else:
        run_sync_packtivity(name, spec, backend)

    (command,) = commands
    if backend == "docker":
        line = next(s for s in command[-1].splitlines() if s.startswith("packtivity-"))
        command = shlex.split(line)
    assert spec["spec"] in command
    assert command[command.index("-t") + 1] == str(spec["toplevel"])
    assert command[command.index("-w") :] == [
        "-w",
        str(name),
        "-r",
        spec["data"][0],
        "-r",
        spec["data"][1],
    ]
