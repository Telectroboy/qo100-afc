"""Use the station's packaged NumPy if it isn't installed globally."""
import os
import sys
os.environ["OPENBLAS_NUM_THREADS"] = "1"
sys.path.append("/etc/cont-init.d/.vara-by-ear/lib")
import numpy as np
