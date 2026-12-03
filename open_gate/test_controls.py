"""Offline controls; native runner mocked."""
import subprocess
from gateway import Gate

calls = []
def runner(root, prompt):
    calls.append(prompt)
    return {"status": "FIXTURE_ONLY"}
def msg(m, p=None, i=1):
    return {"jsonrpc": "2.0", "id": i, "method": m, "params": p or {}}
def start(g):
    assert g.handle(msg("initialize"))["result"]["protocolVersion"] == "2025-11-25"
    assert g.handle({"jsonrpc":"2.0","method":"notifications/initialized"}) is None
    return g
def invoke(g,p="hi"):
    return g.handle(msg("tools/call",{"name":"janus_run_snapshot","arguments":{"prompt":p}}))
g=Gate(runner=runner)
assert "error" in g.handle(msg("tools/list"))
start(g)
assert len(g.handle(msg("tools/list"))["result"]["tools"])==1
assert invoke(g)["result"]["isError"]
assert not calls
g=start(Gate("fixture",True,runner))
assert len(g.handle(msg("tools/list"))["result"]["tools"])==2
assert "error" in invoke(g,"я"*49)
assert "error" in invoke(g,"a\0b")
assert not calls
assert not invoke(g)["result"]["isError"]
assert len(calls)==1
assert invoke(g)["result"]["isError"]
assert len(calls)==1
assert "error" in g.handle(msg("arbitrary/shell"))
def fail(*x): raise subprocess.TimeoutExpired("fixture",1)
g=start(Gate("fixture",True,fail))
assert invoke(g)["result"]["isError"]
assert g.spent
assert invoke(g)["result"]["isError"]
print("Offline controls PASS; native runner mocked")
