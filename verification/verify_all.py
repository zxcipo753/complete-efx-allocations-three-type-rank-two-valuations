"""Run all checks sequentially with temporary binaries and an atomic JSON summary."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
CASES = [
    "verify_main_theorem.cpp",
    "verify_exotic_c3.py",
    "verify_potential_barriers.py",
    "verify_neighborhood_stability.py",
    "verify_wall_and_kkm_obstructions.cpp",
    "verify_rank2_obstructions.py",
]


def command(args, env):
    run = subprocess.run(args, cwd=str(HERE), env=env, capture_output=True, text=True)
    if run.returncode or run.stderr.strip():
        raise RuntimeError((run.stderr or run.stdout or "command failed").strip())
    return run.stdout


def main():
    env = dict(
        os.environ,
        OMP_NUM_THREADS="1",
        OPENBLAS_NUM_THREADS="1",
        MKL_NUM_THREADS="1",
        PYTHONDONTWRITEBYTECODE="1",
        PYTHONOPTIMIZE="0",
    )
    results = {}
    summary = HERE / "verification_summary.json"
    with tempfile.TemporaryDirectory(prefix="fair-division-") as folder:
        for name in CASES:
            try:
                if name.endswith(".cpp"):
                    binary = Path(folder) / Path(name).stem
                    command(
                        [
                            env.get("CXX", "g++"),
                            "-O2",
                            "-std=c++17",
                            "-Wall",
                            "-Wextra",
                            "-Werror",
                            name,
                            "-o",
                            str(binary),
                        ],
                        env,
                    )
                    args = [str(binary)]
                else:
                    args = [sys.executable, name]
                result = json.loads(command(args, env))
                results[name] = dict(exit_code=0, counts=result)
                print(name, "passed", flush=True)
            except (OSError, RuntimeError, ValueError) as error:
                results[name] = dict(exit_code=1)
                print(name, str(error), file=sys.stderr)
                break
    status = int(len(results) != len(CASES) or any(r["exit_code"] for r in results.values()))
    report = dict(exit_code=status, threads=1, checks=results)
    with tempfile.NamedTemporaryFile(mode="w", dir=str(HERE), delete=False) as f:
        f.write(json.dumps(report, indent=2, sort_keys=True) + "\n")
    os.replace(f.name, summary)
    return status


if __name__ == "__main__":
    sys.exit(main())
