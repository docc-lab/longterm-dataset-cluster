# CloudLab cluster with a long-term dataset

This profile mounts the same long-term dataset **read-only at `/mydata`** on
each physical node. It defaults to four Ubuntu 22.04 nodes named `worker0`
through `worker3`.

## Usage

1. Set `dataset` in [profile.py](profile.py) to the URN shown on your CloudLab dataset page. The current value points to the Holes project's dataset at Emulab.
2. Create a CloudLab profile from this Git repository or upload `profile.py`.
3. Choose the number of nodes and instantiate the profile at the site hosting your dataset.

Run `findmnt /mydata` on any node to verify the mount.
