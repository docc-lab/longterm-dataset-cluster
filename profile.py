"""Run Bridges on the Holes Uber dataset at Emulab.

Instructions:
Choose the Emulab cluster and project Holes. Each worker mounts the same
long-term dataset read-only at /mydata. After all nodes are ready, log into
worker0 and run the commands in /proj/Holes/bridges-cluster/README.md.
"""
import geni.portal as portal
import geni.rspec.pg as pg
import geni.rspec.emulab

pc = portal.context
request = pc.makeRequestRSpec()
pc.defineParameter("workers", "Number of physical workers",
                   portal.ParameterType.INTEGER, 4)
params = pc.bindParameters()
if params.workers < 1:
    pc.reportError(portal.ParameterError("Choose at least one worker.", ["workers"]))
pc.verifyParameters()

dataset = "urn:publicid:IDN+emulab.net:holes+ltdataset+uber-traces-holes-emu"
for i in range(params.workers):
    node = request.RawPC("worker%d" % i)
    node.disk_image = "urn:publicid:IDN+emulab.net+image+emulab-ops//UBUNTU22-64-STD"
    disk = request.RemoteBlockstore("traces%d" % i, "/mydata")
    disk.dataset = dataset
    disk.readonly = True
    link = request.Link("storage%d" % i)
    link.addInterface(node.addInterface())
    link.addInterface(disk.interface)
    link.best_effort = True
    link.vlan_tagging = True
pc.printRequestRSpec()
