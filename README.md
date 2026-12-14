# CloudLab cluster with a shared long-term dataset

All workers join one private LAN and see the same files at `/mydata`.
`worker0` mounts the dataset once and shares it over NFSv4. It also runs
workloads and must stay online while the other workers use the dataset.

## Usage

1. Create a CloudLab profile from this Git repository or upload [profile.py](profile.py).
2. Choose the worker count (default 4, including `worker0`), dataset URN, and access mode.
3. Instantiate at the site hosting the dataset and wait for startup to finish on every worker.

| Mode | What happens to writes |
| --- | --- |
| Read-only (default) | All workers can read the dataset. Writes are blocked. |
| Read-write | Writes change the original dataset and persist after termination. |
| Read-write clone | All workers share one writable copy. Changes disappear at termination. |

Existing file permissions still apply. Keep other experiments from writing to
the original dataset while using persistent read-write mode.

On a multi-node cluster, LAN addresses start at `10.77.0.1` for `worker0`,
`10.77.0.2` for `worker1`, and so on. Run `findmnt /mydata` on each worker
to check the mount. Clients should show `10.77.0.1:/` as the source.
