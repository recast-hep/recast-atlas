from __future__ import annotations

import json
import logging
import shlex
import subprocess
import textwrap

from recastatlas.exceptions import BackendNotAvailableException

from .. import exceptions
from .packtivity import packtivity_args

log = logging.getLogger(__name__)

BACKENDS = {}
try:
    from .reana import ReanaBackend

    BACKENDS["reana"] = ReanaBackend()
except (ImportError, exceptions.BackendNotAvailableException):
    pass

try:
    from .kubernetes import KubernetesBackend

    BACKENDS["kubernetes"] = KubernetesBackend()
except (ImportError, exceptions.BackendNotAvailableException):
    pass

try:
    from .local import LocalBackend

    BACKENDS["local"] = LocalBackend()
except (ImportError, exceptions.BackendNotAvailableException):
    pass

try:
    from .docker import DockerBackend, setup_docker

    BACKENDS["docker"] = DockerBackend()
except (ImportError, exceptions.BackendNotAvailableException):
    pass


def get_shell_packtivity(name, spec, backend):
    shellcmd = ["packtivity-util", "shell", *packtivity_args(name, spec)]
    if backend == "local":
        return subprocess.check_output(shellcmd).decode("ascii")
    if backend == "docker":
        command, dockerconfig = setup_docker()
        script = f"""\
mkdir -p ~/.docker
echo '{json.dumps(dockerconfig)}' > ~/.docker/config.json
{shlex.join(shellcmd)}
        """
        command += ["sh", "-c", textwrap.dedent(script)]
        return subprocess.check_output(command).decode("ascii")


def run_sync_packtivity(name, spec, backend):
    assert backend in ["local", "docker"]
    BACKENDS[backend].run_packtivity(name, spec)


def run_sync(name, spec, backend):
    assert backend in ["local", "docker"]
    BACKENDS[backend].run_workflow(name, spec)


def run_async(name, spec, backend):
    assert backend in ["kubernetes", "reana"]
    return BACKENDS[backend].submit(name, spec)


def check_async(name, backend):
    assert backend in ["kubernetes", "reana"]
    return BACKENDS[backend].check_workflow(name)


def check_backend(backend):
    try:
        return BACKENDS[backend].check_backend()
    except KeyError:
        raise BackendNotAvailableException


def install_backend(backend):
    pass
