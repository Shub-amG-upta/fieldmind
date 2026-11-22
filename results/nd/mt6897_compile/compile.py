# Shubham's step (3), unchanged: AOT-compile the extracted .tflite for MediaTek MT6897.
import sys, time
from ai_edge_litert.aot import aot_compile as A
from ai_edge_litert.aot.vendors.mediatek import target as T
src, out = sys.argv[1], sys.argv[2]
t0 = time.time()
r = A.aot_compile(src, output_dir=out, target=T.Target(T.SocModel.MT6897))
print("print(r):"); print(r)
print(f"elapsed_s {time.time()-t0:.1f}")
