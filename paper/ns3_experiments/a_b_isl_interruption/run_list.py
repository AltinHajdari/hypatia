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

from pathlib import Path


EXPERIMENT_DIR = Path(__file__).resolve().parent
PAPER_DIR = EXPERIMENT_DIR.parent.parent
RUNS_DIR = EXPERIMENT_DIR / "runs"
SIMULATOR_DIR = PAPER_DIR.parent / "ns3-sat-sim" / "simulator"


def get_tcp_run_list():
    # Use the first 30 seconds of the Kuiper Istanbul to Nairobi scenario.
    common = {
        "satellite_network": "kuiper_630_isls_plus_grid_ground_stations_top_100_algorithm_free_one_only_over_isls",
        "dynamic_state": "dynamic_state_100ms_for_200s",
        "dynamic_state_update_interval_ns": 100_000_000,
        "simulation_end_time_ns": 30_000_000_000,
        "data_rate_megabit_per_s": 10.0,
        "queue_size_pkt": 100,
        "isl_utilization_tracking_interval_ns": 1_000_000_000,
        "from_id": 1170,  # Istanbul
        "to_id": 1252,    # Nairobi
        "tcp_socket_type": "TcpCubic",
    }

    return [
        dict(common, name="cubic_baseline", interruption=None),
        dict(
            common,
            name="cubic_2s_interruption",
            interruption={
                # Both the data and ACK paths use this ISL from 12 to 14 s.
                "node_a": 1034,
                "node_b": 1035,
                "start_ns": 12_000_000_000,
                "duration_ns": 2_000_000_000,
            },
        ),
    ]
