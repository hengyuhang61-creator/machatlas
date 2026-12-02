"""Command line for explicit input acquisition and offline replay."""
import argparse
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import platform
import sys
from zipfile import BadZipFile

from . import __version__
from .io import DEFAULT_INPUTS, ROOT, case_inputs, digest, json_write

CASES = ("m205", "m25", "hmve")
DEFAULT_OUTPUT = ROOT / "results/local/replay"

def main(argv=None):
    parser = argparse.ArgumentParser(description="SWBLI Physics Bench offline replay")
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("action", choices=("fetch", "run"))
    parser.add_argument("case", choices=(*CASES, "all"))
    parser.add_argument("--inputs", type=Path, default=DEFAULT_INPUTS)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args(argv)
    if args.action == "run":
        import numpy as np
        from . import figures, hmve, m205, m25
        runners = {"m205": (m205.run, figures.m205), "m25": (m25.run, figures.m25),
                   "hmve": (hmve.run, figures.hmve)}

    try:
        for case in CASES if args.case == "all" else (args.case,):
            directory, records = case_inputs(case, args.inputs, fetch=args.action == "fetch")
            if args.action == "fetch":
                print(f"{case}: verified {len(records)} input files in {directory}")
                continue
            run_case, plot_case = runners[case]
            out = args.out / case
            if out.resolve().is_relative_to(args.inputs.resolve()):
                raise ValueError("output directory overlaps the input cache")
            out.mkdir(parents=True, exist_ok=True)
            with TemporaryDirectory(prefix=".replay-", dir=out) as temporary:
                stage = Path(temporary)
                data = run_case(directory, stage)
                plot_case(stage, *data)
                outputs = {}
                for path in sorted(stage.iterdir()):
                    outputs[path.name] = {"bytes": path.stat().st_size, "sha256": digest(path)}
                    path.replace(out / path.name)
            code = [*sorted((ROOT / "analysis").glob("*.py")), ROOT / "sources/inputs.json",
                    ROOT / "requirements.txt"]
            json_write(out / "receipt.json", dict(
                case=case, status="OFFLINE_POSTPROCESSING", version=__version__,
                generated_utc=datetime.now(timezone.utc).isoformat(),
                command=[Path(sys.executable).name, "-m", "analysis", *(argv if argv is not None else sys.argv[1:])],
                runtime={"python": platform.python_version(), "platform": platform.platform(),
                         "numpy": np.__version__, "matplotlib": figures.matplotlib.__version__},
                inputs=records, outputs=outputs,
                code_sha256={p.relative_to(ROOT).as_posix(): digest(p) for p in code},
            ))
            print(f"{case}: recomputed and wrote {len(outputs)} artifacts to {out}")
    except (OSError, ValueError, KeyError, AssertionError, BadZipFile, StopIteration) as exc:
        print(f"SWBLI input or analysis error: {exc}", file=sys.stderr)
        return 2
    return 0

if __name__ == "__main__":
    raise SystemExit(main())

