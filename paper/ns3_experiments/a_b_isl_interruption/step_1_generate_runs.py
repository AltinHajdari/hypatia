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

from run_list import EXPERIMENT_DIR, PAPER_DIR, RUNS_DIR, get_tcp_run_list


def main():
    runs = get_tcp_run_list()
    templates = EXPERIMENT_DIR / "templates"
    config_template = (templates / "template_tcp_a_b_config_ns3.properties").read_text()
    schedule_template = (templates / "template_tcp_a_b_schedule.csv").read_text()

    for run in runs:
        state = PAPER_DIR / "satellite_networks_state" / "gen_data" / run["satellite_network"] / run["dynamic_state"]
        if not (state / "fstate_0.txt").is_file():
            raise SystemExit(f"Missing forwarding state at {state}. Generate the Kuiper paper scenario first.")
        if (RUNS_DIR / run["name"] / "logs_ns3").exists():
            raise SystemExit(f"Move {RUNS_DIR} to preserve its results before generating new runs.")

    for run in runs:
        run_dir = RUNS_DIR / run["name"]
        run_dir.mkdir(parents=True, exist_ok=True)

        interruption = run["interruption"]
        parameters = ["enable_isl_interruption=false"]
        if interruption is not None:
            parameters = ["enable_isl_interruption=true"]
            parameters.extend(f"isl_interruption_{key}={value}" for key, value in interruption.items())

        replacements = {
            "[SATELLITE-NETWORK]": run["satellite_network"],
            "[DYNAMIC-STATE]": run["dynamic_state"],
            "[DYNAMIC-STATE-UPDATE-INTERVAL-NS]": run["dynamic_state_update_interval_ns"],
            "[SIMULATION-END-TIME-NS]": run["simulation_end_time_ns"],
            "[ISL-DATA-RATE-MEGABIT-PER-S]": run["data_rate_megabit_per_s"],
            "[GSL-DATA-RATE-MEGABIT-PER-S]": run["data_rate_megabit_per_s"],
            "[ISL-MAX-QUEUE-SIZE-PKTS]": run["queue_size_pkt"],
            "[GSL-MAX-QUEUE-SIZE-PKTS]": run["queue_size_pkt"],
            "[ISL-UTILIZATION-TRACKING-INTERVAL-NS]": run["isl_utilization_tracking_interval_ns"],
            "[TCP-SOCKET-TYPE]": run["tcp_socket_type"],
            "[ISL-INTERRUPTION-CONFIG]": "\n".join(parameters),
        }
        config = config_template
        for key, value in replacements.items():
            config = config.replace(key, str(value))
        (run_dir / "config_ns3.properties").write_text(config)

        schedule = schedule_template.replace("[FROM]", str(run["from_id"])).replace("[TO]", str(run["to_id"]))
        (run_dir / "schedule.csv").write_text(schedule)

    print(f"Generated {len(runs)} runs in {RUNS_DIR}")


if __name__ == "__main__":
    main()
