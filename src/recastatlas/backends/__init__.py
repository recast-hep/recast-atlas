from __future__ import annotations

import json
import logging
import os
import shlex
import subprocess
import textwrap
from importlib.util import find_spec

from recastatlas.backends.docker import DockerBackend, setup_docker

from .. import exceptions

log = logging.getLogger(__name__)

BACKENDS = {"docker": DockerBackend()}


def _get_backend(name):
    """Load an optional backend on first use, preserving errors from its imports."""
    if name in BACKENDS:
        return BACKENDS[name]

    if name == "local" and find_spec("yadage") is not None:
        from .local import LocalBackend

        backend = LocalBackend()
    elif name == "kubernetes" and find_spec("kubernetes") is not None:
        from .kubernetes import KubernetesBackend

        backend = KubernetesBackend()
    elif (
        name == "reana"
        and find_spec("reana_client") is not None
        and find_spec("reana_commons") is not None
    ):
        from .reana import ReanaBackend

        backend = ReanaBackend()
    else:
        message = f"Backend '{name}' is not installed"
        raise exceptions.BackendNotAvailableException(message)

    BACKENDS[name] = backend
    return backend


def get_shell_packtivity(name, spec, backend):
    workname = name
    shellcmd = (
        "packtivity-util shell {spec} -t {toplevel}  -w {workname} {readdirs}".format(
            spec=spec["spec"],
            toplevel=spec["toplevel"],
            workname=workname,
            readdirs=" ".join(
                [f"-r {os.path.realpath(d)}" for d in spec.get("data", [])]
            ),
        )
    )
    if backend == "local":
        return subprocess.check_output(shlex.split(shellcmd)).decode("ascii")
    if backend == "docker":
        command, dockerconfig = setup_docker()
        script = f"""\
mkdir -p ~/.docker
echo '{json.dumps(dockerconfig)}' > ~/.docker/config.json
{shellcmd}
        """
        command += ["sh", "-c", textwrap.dedent(script)]
        return subprocess.check_output(command).decode("ascii")


def run_sync_packtivity(name, spec, backend):
    assert backend in ["local", "docker"]
    _get_backend(backend).run_packtivity(name, spec)


def run_sync(name, spec, backend):
    assert backend in ["local", "docker"]
    _get_backend(backend).run_workflow(name, spec)


def run_async(name, spec, backend):
    assert backend in ["kubernetes", "reana"]
    return _get_backend(backend).submit(name, spec)


def check_async(name, backend):
    assert backend in ["kubernetes", "reana"]
    return _get_backend(backend).check_workflow(name)


def check_backend(backend):
    return _get_backend(backend).check_backend()


def install_backend(backend):
    pass
