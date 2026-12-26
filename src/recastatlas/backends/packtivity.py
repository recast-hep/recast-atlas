from __future__ import annotations

import os


def packtivity_args(name, spec, *parfiles):
    """Keep paths as separate arguments for packtivity-run and packtivity-util shell."""
    args = [spec["spec"], "-t", spec["toplevel"], *parfiles, "-w", name]
    for directory in spec.get("data", []):
        args.extend(["-r", os.path.realpath(directory)])
    return [str(arg) for arg in args]
