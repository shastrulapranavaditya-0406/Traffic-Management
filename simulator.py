"""SIMULATION MODE only. This does not control real traffic signals."""
import json, random, time

junctions = ["J1","J2","J3","J4","J5"]
network = {"J1":["J2"],"J2":["J1","J3","J4"],"J3":["J2"],"J4":["J2","J5"],"J5":["J4"]}
state = {j: {"vehicles": random.randint(80,300), "queue": random.randint(10,70)} for j in junctions}

for tick in range(20):
    for j in junctions:
        state[j]["vehicles"] = max(10, state[j]["vehicles"] + random.randint(-15,25))
        state[j]["queue"] = max(2, state[j]["queue"] + random.randint(-8,10))
    print(json.dumps({"tick": tick, "state": state}))
    time.sleep(1)
