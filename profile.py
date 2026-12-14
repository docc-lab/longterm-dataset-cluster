"""A cluster of physical machines sharing one long-term dataset.

Instructions:
Choose the site hosting your dataset. All workers share a private LAN.
worker0 mounts the dataset and serves /mydata to the others over NFS.
Wait for startup to finish on all workers before using the directory.
Persistent writes change the original dataset. Clone writes are temporary.
"""
import base64

import geni.portal as portal
import geni.rspec.pg as pg
import geni.rspec.emulab

pc = portal.context
request = pc.makeRequestRSpec()
pc.defineParameter("workers", "Number of physical workers (including worker0)",
                   portal.ParameterType.INTEGER, 4)
pc.defineParameter("dataset", "Dataset URN", portal.ParameterType.STRING,
                   "urn:publicid:IDN+emulab.net:holes+ltdataset+uber-traces-holes-emu")
modes = [("ro", "Read-only"),
         ("rw", "Read-write (persistent changes to the original)"),
         ("clone", "Read-write clone (discard changes at termination)")]
pc.defineParameter("mode", "Dataset access", portal.ParameterType.STRING, "ro", modes)
params = pc.bindParameters()
if not 1 <= params.workers <= 65534:
    pc.reportError(portal.ParameterError("Choose 1 to 65534 workers for the /16 LAN.", ["workers"]))
if not params.dataset.strip():
    pc.reportError(portal.ParameterError("Enter the dataset URN.", ["dataset"]))
pc.verifyParameters()

# Embed startup scripts so profile.py also works as a standalone upload.
common = r"""
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
install_package() {
    if ! dpkg-query -W -f='${Status}' "$1" 2>/dev/null | grep -qx 'install ok installed'; then
        apt-get -o Acquire::Retries=3 update
        apt-get -o DPkg::Lock::Timeout=180 -o Acquire::Retries=3 install -y "$1"
    fi
}
"""
server = r"""
install_package nfs-kernel-server
# Never export the underlying directory if the blockstore failed to mount.
for attempt in {1..120}; do
    if mountpoint -q /mydata; then break; fi
    sleep 5
done
findmnt -rn -M /mydata -O "$mode"
mkdir -p /etc/exports.d
echo "/mydata 10.77.0.0/16($mode,sync,root_squash,no_subtree_check,fsid=0,mountpoint)" > /etc/exports.d/cluster.exports
systemctl start nfs-server.service
exportfs -ra
"""
client = r"""
install_package nfs-common
if ! mountpoint -q /mydata; then
    mkdir -p /mydata
    # Retry while worker0 installs the server and waits for the dataset.
    for attempt in {1..180}; do
        if mount -t nfs -o "vers=4,proto=tcp,$mode,hard,retry=0" 10.77.0.1:/ /mydata; then
            break
        fi
        sleep 5
    done
fi
findmnt -rn -M /mydata -S 10.77.0.1:/ -O "$mode"
"""


def startup(script):
    mode = "ro" if params.mode == "ro" else "rw"
    body = common + "\nmode=" + mode + "\n" + script
    encoded = base64.b64encode(body.encode("utf-8")).decode("ascii")
    return pg.Execute(shell="sh", command="echo %s | base64 -d | sudo bash" % encoded)


def shared_link(link):
    # Let the server's storage and LAN traffic share a physical interface.
    link.best_effort = True
    link.vlan_tagging = True
    link.link_multiplexing = True
    return link


if params.workers > 1:
    lan = shared_link(request.LAN("cluster"))

for i in range(params.workers):
    node = request.RawPC("worker%d" % i)
    node.disk_image = "urn:publicid:IDN+emulab.net+image+emulab-ops//UBUNTU22-64-STD"
    if i == 0:
        primary = node
    if params.workers > 1:
        iface = node.addInterface()
        address = "10.77.%d.%d" % divmod(i + 1, 256)
        iface.addAddress(pg.IPv4Address(address, "255.255.0.0"))
        lan.addInterface(iface)
        node.addService(startup(server if i == 0 else client))

# Only worker0 mounts the block device. All clients share that filesystem,
# including when CloudLab creates a temporary writable clone.
disk = request.RemoteBlockstore("dataset", "/mydata")
disk.dataset = params.dataset.strip()
disk.readonly = params.mode == "ro"
disk.rwclone = params.mode == "clone"
storage = shared_link(request.Link("storage"))
storage.addInterface(primary.addInterface())
storage.addInterface(disk.interface)
pc.printRequestRSpec()
