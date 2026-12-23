"""Starts the training. Run train.bat, or: .venv\\Scripts\\python train.py --minutes 30"""
import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")   # one thread per fight process
os.environ.setdefault("OMP_NUM_THREADS", "1")

if __name__ == "__main__":
    from learner import main   # imported here so fight processes do not load PyTorch
    main()
