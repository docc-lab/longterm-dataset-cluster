# CloudLab cluster for Uber trace simulations

[profile.py](profile.py) requests physical Ubuntu 22.04 machines at Emulab for
[Bridges](https://github.com/docc-lab/bridges) experiments. Each machine mounts
the same long-term dataset, `uber-traces-holes-emu`, **read-only at `/mydata`**.
The default is four machines named `worker0` through `worker3`.

This repository defines the infrastructure. The Uber traces and the Bridges
launcher are separate resources that require access to the `Holes` project.
Starting the experiment leaves the workers idle until you launch a run.

## Create the CloudLab profile

1. In [CloudLab](https://www.cloudlab.us/), choose **Experiments → Create Experiment Profile** and select the `Holes` project.
2. Choose **Git Repo**, enter `https://github.com/docc-lab/longterm-dataset-cluster.git`, and save the profile. CloudLab needs anonymous read access to the repository. If the repository is private, upload [profile.py](profile.py) directly instead.
3. Instantiate the profile at **Emulab (Utah)**. Set **Number of physical workers** to the number of machines you want, including `worker0`. The minimum is one.
4. Wait for all machines to become ready, then SSH into `worker0`.

For another project, change the `dataset` URN in [profile.py](profile.py) to a
dataset accessible at the chosen site. The Bridges commands below depend on
the Holes project filesystem and its prepared Day 1 trace store.

## Run Bridges from worker0

Check that `findmnt` shows `ro` in the mount options and that the shared
launcher and trace store are readable.

```bash
findmnt /mydata
cd /proj/Holes/bridges-cluster
ls -lh run.py /mydata/uber/verify_build_20261204/day1.store
```

The launcher uses noninteractive SSH from `worker0` to the other machines.
See `/proj/Holes/bridges-cluster/README.md` for SSH checks and scratch space
requirements. For the default four machines, start with 1,000 traces.

```bash
nodes=4
out="/proj/Holes/$USER-pcrb-$(date +%Y%m%d-%H%M%S)"
python3 run.py "$nodes" --mode pcrb --limit 1000 --out "$out"
cat "$out/summary.json"
```

Set `nodes` to match the experiment. The optional `--workers` flag controls
physical cores **per machine** and defaults to four. To process all 521,305
Day 1 traces, omit `--limit 1000` and choose a fresh output directory.

| Mode | Workload |
| --- | --- |
| `pcrb`, `cgprb` | Measure modeled baggage and emitted attribute sizes with `trace_sim`. |
| `pb0`, `cgp0` | Simulate span loss and reconstruction with `trace_recon`. Use `--drop` to change the default probability of 0.5. |

Each machine processes a disjoint range of whole traces. SB3 size simulation
depends on queue state across traces, so this launcher excludes it.

The launcher writes combined counts to `summary.json`, per-trace records to
`combined.csv`, and logs to numbered worker directories. Keep results on the
shared project filesystem. Temporary files on the workers disappear when the
experiment ends.
