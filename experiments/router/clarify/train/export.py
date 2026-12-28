import numpy as np, onnx
from onnx import numpy_helper as nh
from safetensors.numpy import load_file
from pathlib import Path
import sys

if sys.argv[1:] not in (["s1637"], ["s2017"]):
    raise SystemExit("Expected s1637 or s2017")
p = Path(__file__).resolve().parent / sys.argv[1]
m = onnx.load("model_qint8_arm64.onnx")
a = load_file(p / "encoder.safetensors")
base = load_file(Path("contrast/base.safetensors"))
t = {x.name: x for x in m.graph.initializer}


def write(name, value):
    new = nh.from_array(np.asarray(value), name=name)
    assert new.dims == t[name].dims and new.data_type == t[name].data_type
    t[name].CopyFrom(new)


done = set()
for k, v in a.items():
    if k in t:
        assert np.allclose(nh.to_array(t[k]), base[k], atol=0.00001)
        write(k, v)
        done.add(k)
for node in m.graph.node:
    if node.op_type != "MatMulInteger" or node.input[1] not in t:
        continue
    name = node.input[1].removesuffix("_quantized")
    k = ".".join(node.name.split("/")[1:-1]) + ".weight"
    assert k in a and k not in done
    w = a[k].T
    assert (
        np.max(
            np.abs(nh.to_array(t[node.input[1]]) * nh.to_array(t[name + "_scale"]) - base[k].T)
            / nh.to_array(t[name + "_scale"])
        )
        < 0.5001
    )
    scale = np.maximum(np.abs(w).max(0) / 127, 1e-12)
    write(name + "_scale", scale)
    write(node.input[1], np.rint(w / scale).clip(-127, 127).astype("int8"))
    assert not np.any(nh.to_array(t[name + "_zero_point"]))
    done.add(k)
assert done == set(a) and len(done) == 96
onnx.checker.check_model(m)
onnx.save(m, p / "gate.onnx")
