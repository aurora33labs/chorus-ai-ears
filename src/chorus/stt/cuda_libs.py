"""Librerías CUDA para faster-whisper (CTranslate2) en Windows y Linux con GPU NVIDIA.

CTranslate2 no trae cuBLAS ni cuDNN: los busca en el sistema y, si faltan, la primera
inferencia falla y Chorus sigue en CPU (unas 10 veces más lento). El extra `gpu`
(`uv sync --extra gpu`) instala cuBLAS como paquete de Python (nvidia-cublas-cu12; cuDNN es
opcional y se carga si está); aquí se cargan antes que CTranslate2 para que las encuentre
sin tocar el sistema ni el PATH del usuario.
"""

import ctypes
import os
import sys
from pathlib import Path

_done = False
loaded: list[str] = []  # para el diagnóstico


def _nvidia_root() -> Path | None:
    try:
        import nvidia  # paquete de espacio de nombres que crean los wheels de NVIDIA
    except ImportError:
        return None
    paths = list(getattr(nvidia, "__path__", []))
    return Path(paths[0]) if paths else None


def preload() -> list[str]:
    """Carga cuBLAS (y cuDNN si está) desde los wheels de NVIDIA. Idempotente; nunca falla."""
    global _done
    if _done:
        return loaded
    _done = True
    root = _nvidia_root()
    if root is None:
        return loaded
    if sys.platform == "win32":
        for sub in ("cublas", "cudnn", "cuda_nvrtc"):
            bin_dir = root / sub / "bin"
            if bin_dir.is_dir():
                os.add_dll_directory(str(bin_dir))
                os.environ["PATH"] = f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}"
                loaded.append(sub)
        return loaded
    # Linux: cargar con RTLD_GLOBAL para que CTranslate2 resuelva los símbolos al abrirlas por nombre
    for sub, patterns in (("cublas", ("libcublasLt.so.*", "libcublas.so.*")), ("cudnn", ("libcudnn*.so.*",))):
        lib_dir = root / sub / "lib"
        for pattern in patterns:
            for lib in sorted(lib_dir.glob(pattern)):
                try:
                    ctypes.CDLL(str(lib), mode=ctypes.RTLD_GLOBAL)
                except OSError:
                    continue
                if sub not in loaded:
                    loaded.append(sub)
    return loaded
