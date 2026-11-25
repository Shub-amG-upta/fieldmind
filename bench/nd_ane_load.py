"""M9-G4: keep the Apple Neural Engine busy with one of M9-52's small Core ML programs (results/nd/m9_ane_mac/*.mlpackage), in a loop,
until killed. Fixed random input (seed 0). Writes the number of predictions done to <out> every 100 predictions. No result is scored."""
from __future__ import annotations

import sys
import time

import numpy as np


def main(path: str, out: str) -> None:
    import coremltools as ct
    m = ct.models.MLModel(path, compute_units=ct.ComputeUnit.CPU_AND_NE)
    shape = [int(d) for d in m.get_spec().description.input[0].type.multiArrayType.shape]
    x = np.random.default_rng(0).standard_normal(shape).astype(np.float16)
    n = 0
    while True:
        m.predict({"x": x})
        n += 1
        if n % 100 == 0:
            with open(out, "w") as f:
                f.write(f"{n} {time.time():.0f}\n")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
