# The MIT License (MIT)
#
# Copyright (c) 2020 ETH Zurich
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

import subprocess

from run_list import RUNS_DIR, SIMULATOR_DIR, get_tcp_run_list


def main():
    for run in get_tcp_run_list():
        run_dir = RUNS_DIR / run["name"]
        if not all((run_dir / name).is_file() for name in ("config_ns3.properties", "schedule.csv")):
            raise SystemExit("Generate the run configurations with step_1_generate_runs.py first.")

        logs_dir = run_dir / "logs_ns3"
        finished = logs_dir / "finished.txt"
        if finished.is_file() and finished.read_text().strip() == "Yes":
            print(f"Already finished {run['name']}")
            continue
        if logs_dir.exists():
            raise SystemExit(f"Move the incomplete log directory before retrying: {logs_dir}")
        logs_dir.mkdir()

        console = logs_dir / "console.txt"
        print(f"Running {run['name']}. Console output: {console}", flush=True)
        with console.open("w") as output:
            result = subprocess.run(
                ["./ns3", "run", "--no-build", "main_satnet", "--", f"--run_dir={run_dir}"],
                cwd=SIMULATOR_DIR,
                stdout=output,
                stderr=subprocess.STDOUT,
            )
        if result.returncode or not finished.is_file() or finished.read_text().strip() != "Yes":
            raise SystemExit(f"Run failed. See {console}")
        print(f"Finished {run['name']}")


if __name__ == "__main__":
    main()
