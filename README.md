# AI Workbench Template

Plantilla clonable para crear rápido un entorno Python de I+D con `uv`, `.venv`,
extras por perfil, kernel Jupyter y selección controlada de PyTorch.

## Objetivo

Este repo está pensado para exploración y desarrollo aplicado: visión artificial,
machine learning, notebooks, prototipos reproducibles y código Python reusable bajo
`src/`.

La decisión importante es que `uv` es la fuente de verdad para el entorno. El
`config.yaml` no reemplaza al `pyproject.toml`; solo decide qué perfil instalar.

## Requisitos

- `uv` instalado y disponible en `PATH`.
- Python 3.12 gestionado por `uv` o instalado localmente.
- En GPU NVIDIA, driver compatible con el backend PyTorch elegido.

Instalación de `uv`:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

En Windows PowerShell:

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

## Arranque rápido

```bash
git clone <repo>
cd ai-workbench-template
uv run scripts/bootstrap.py --config config.yaml
```

El bootstrap hace cuatro cosas:

1. Lee `config.yaml`.
2. Ejecuta `uv sync` con los extras seleccionados.
3. Instala PyTorch si se configura un backend distinto de `skip`.
4. Registra un kernel Jupyter si está activado.

## Configuración

Ejemplo de `config.yaml`:

```yaml
environment:
  platform: auto
  python: "3.12"
  extras: [vision, ml, notebook]
  torch: prompt-auto

jupyter:
  install_kernel: true
  kernel_name: theker-ai
  display_name: "THEKER AI Workbench"
```

Campos relevantes:

- `platform`: `auto`, `wsl`, `linux`, `windows` o `mac`.
- `extras`: combinación de `vision`, `ml` y `notebook`.
- `torch`: `prompt-auto`, `cpu`, `cu126`, `cu128`, `cu130` o `skip`.

Para un entorno sin PyTorch:

```yaml
environment:
  torch: skip
```

Para forzar CPU:

```yaml
environment:
  torch: cpu
```

## Dependencias

Base:

- `numpy`
- `pydantic`
- `pyyaml`
- `rich`
- `tqdm`
- `python-dotenv`

Extra `vision`:

- `opencv-python`
- `pillow`
- `matplotlib`

Extra `ml`:

- `pandas`
- `scikit-learn`
- `scipy`
- `seaborn`
- `huggingface-hub`
- `datasets`
- `transformers`
- `accelerate`
- `safetensors`

Extra `notebook`:

- `jupyterlab`
- `ipykernel`
- `ipywidgets`

Grupo `dev`:

- `pytest`
- `ruff`

## Comandos útiles

Sin bootstrap:

```bash
uv sync --extra vision --extra ml --extra notebook
```

Instalar kernel manualmente:

```bash
uv run python -m ipykernel install --user --name theker-ai --display-name "THEKER AI Workbench"
```

Comprobar imports principales:

```bash
uv run python -c "import sys; print(sys.version); import numpy, pandas, cv2, sklearn; print('ok')"
```

Listar kernels:

```bash
uv run python -m jupyter kernelspec list
```

Tests y lint:

```bash
uv run pytest
uv run ruff check .
```

Comprobar PyTorch:

```bash
uv run python -c "import torch; print(torch.__version__); print(torch.cuda.is_available())"
```

## Notas técnicas

PyTorch no está declarado como dependencia normal en `pyproject.toml`. Es
intencionado: el backend CPU/CUDA/MPS cambia el índice de wheels y conviene
instalarlo de forma explícita con `uv pip install --torch-backend`.

`prompt-auto` intenta sugerir un backend usando `nvidia-smi`. Esa detección no
sustituye a una validación real. Después de instalar PyTorch, comprueba siempre:

```bash
uv run python -c "import torch; print(torch.__version__); print(torch.cuda.is_available())"
```
