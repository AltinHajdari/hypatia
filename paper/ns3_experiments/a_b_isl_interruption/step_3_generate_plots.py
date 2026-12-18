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

import csv
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from run_list import EXPERIMENT_DIR, RUNS_DIR, SIMULATOR_DIR, get_tcp_run_list


NS_PER_SECOND = 1_000_000_000
GOODPUT_BIN_NS = 200_000_000
PLOTTER_DIR = SIMULATOR_DIR / "contrib" / "basic-sim" / "tools" / "plotting" / "plot_tcp_flow"


def plot_standard_tcp_metrics(run):
    run_name = run["name"]
    outputs = {
        "logs_ns3": RUNS_DIR / run_name / "logs_ns3",
        "data": EXPERIMENT_DIR / "data" / run_name,
        "pdf": EXPERIMENT_DIR / "pdf" / run_name,
    }
    outputs["data"].mkdir(parents=True, exist_ok=True)
    outputs["pdf"].mkdir(parents=True, exist_ok=True)

    # BasicSim's plotter writes a temporary gnuplot script in its working directory.
    with tempfile.TemporaryDirectory() as work_dir:
        work_dir = Path(work_dir)
        for metric in ("cwnd", "progress", "rtt", "rate"):
            template = f"plot_tcp_flow_time_vs_{metric}.plt"
            shutil.copyfile(PLOTTER_DIR / template, work_dir / template)
        for name, directory in outputs.items():
            (work_dir / name).symlink_to(directory, target_is_directory=True)
        subprocess.run(
            [sys.executable, "-B", str(PLOTTER_DIR / "plot_tcp_flow.py"),
             "logs_ns3", "data", "pdf", "0", str(NS_PER_SECOND)],
            cwd=work_dir,
            check=True,
        )


def receiver_goodput(logs, duration_ns):
    edges_ns = list(range(0, duration_ns, GOODPUT_BIN_NS)) + [duration_ns]
    received_in_bin = [0] * (len(edges_ns) - 1)
    previous = 0
    with (logs / "tcp_flow_0_received.csv").open(newline="") as stream:
        for row in csv.DictReader(stream):
            time_ns = int(row["time_ns"])
            received = int(row["received_bytes"])
            # The final cumulative sample is written at the simulation end.
            index = min(time_ns // GOODPUT_BIN_NS, len(received_in_bin) - 1)
            received_in_bin[index] += received - previous
            previous = received

    widths_s = [(end - start) / NS_PER_SECOND for start, end in zip(edges_ns, edges_ns[1:])]
    rates = [received * 8 / (1e6 * width_s) for received, width_s in zip(received_in_bin, widths_s)]
    return [edge / NS_PER_SECOND for edge in edges_ns], rates


def plot_interruption_comparison(runs):
    figure, (goodput_ax, retransmission_ax) = plt.subplots(2, 1, sharex=True, figsize=(8, 5), constrained_layout=True)

    for run in runs:
        logs = RUNS_DIR / run["name"] / "logs_ns3"
        duration_ns = run["simulation_end_time_ns"]
        label = "Baseline" if run["interruption"] is None else "ISL interruption"
        edges_s, rates = receiver_goodput(logs, duration_ns)
        goodput = goodput_ax.stairs(rates, edges_s, label=label)

        with (logs / "tcp_flow_0_retransmissions.csv").open(newline="") as stream:
            retries_s = [int(row["time_ns"]) / NS_PER_SECOND for row in csv.DictReader(stream)]
        retransmission_ax.step(
            [0, *retries_s, duration_ns / NS_PER_SECOND],
            [*range(len(retries_s) + 1), len(retries_s)],
            where="post",
            color=goodput.get_edgecolor(),
        )

    interrupted_run = next(run for run in runs if run["interruption"] is not None)
    events_file = RUNS_DIR / interrupted_run["name"] / "logs_ns3" / "isl_interruption_events.csv"
    with events_file.open(newline="") as stream:
        events_s = {row["event"]: int(row["time_ns"]) / NS_PER_SECOND for row in csv.DictReader(stream)}

    for axis in (goodput_ax, retransmission_ax):
        axis.axvspan(events_s["down"], events_s["up"], color="0.85", zorder=0)
        axis.grid(alpha=0.25)

    goodput_ax.set_title("Istanbul to Nairobi (TCP CUBIC)")
    goodput_ax.set_ylabel("Receiver goodput (Mbit/s)")
    goodput_ax.legend()
    retransmission_ax.set_ylabel("Cumulative retransmitted\nsegments")
    retransmission_ax.set_xlabel("Simulation time (s)")
    retransmission_ax.set_xlim(0, interrupted_run["simulation_end_time_ns"] / NS_PER_SECOND)

    output = EXPERIMENT_DIR / "pdf" / "isl_interruption_comparison.pdf"
    figure.savefig(output)
    plt.close(figure)
    print(f"Produced plot: {output}")


def main():
    runs = get_tcp_run_list()
    for run in runs:
        finished = RUNS_DIR / run["name"] / "logs_ns3" / "finished.txt"
        if not finished.is_file() or finished.read_text().strip() != "Yes":
            raise SystemExit(f"Run {run['name']} successfully before plotting.")
    for run in runs:
        plot_standard_tcp_metrics(run)
    plot_interruption_comparison(runs)


if __name__ == "__main__":
    main()
