# AI Workbench Template

Plantilla clonable para proyectos de IA y robótica con Python 3.12, `uv` y PyTorch.
Detecta GPU automáticamente. Un solo comando tras clonar.

---

## Requisitos previos

- [`uv`](https://docs.astral.sh/uv/) instalado en PATH
- Python 3.12 (uv lo gestiona solo)
- GPU NVIDIA opcional — se detecta automáticamente

**Instalar uv en Windows:**
```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

**Instalar uv en Linux/Mac/WSL:**
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

---

## Usar esta plantilla para un proyecto nuevo

### 1. Crear repo propio en GitHub

Ve a [github.com/new](https://github.com/new), crea un repo **vacío** (sin README, sin .gitignore, sin licencia) y copia la URL.

### 2. Clonar esta plantilla

```bash
git clone https://github.com/TU_USUARIO/ai-workbench-template.git mi-proyecto
cd mi-proyecto
```

### 3. Instalar entorno

```bash
uv run scripts/bootstrap.py --config config.yaml
```

Esto hace en orden:
1. `uv sync` — instala todas las deps Python en `.venv`
2. Detecta GPU con `nvidia-smi` → elige backend CUDA o CPU automáticamente
3. Instala PyTorch con el backend correcto
4. Registra el kernel Jupyter

### 4. Limpiar y dejar el entorno listo para trabajar

Una vez instalado todo correctamente, limpia los archivos de la plantilla que ya no necesitas.

**En PowerShell:**
```powershell
# Borrar archivos de la plantilla
Remove-Item README.md
Remove-Item notebooks\.gitkeep
Remove-Item -Recurse -Force .git

# Reinicializar git limpio y apuntar a tu repo
git init
git add .
git commit -m "initial commit"
git remote add origin https://github.com/TU_USUARIO/mi-proyecto.git
git branch -M main
git push -u origin main
```

**En Linux/Mac/WSL:**
```bash
rm README.md
rm notebooks/.gitkeep
rm -rf .git

git init
git add .
git commit -m "initial commit"
git remote add origin https://github.com/TU_USUARIO/mi-proyecto.git
git branch -M main
git push -u origin main
```

### 5. Personalizar para tu proyecto

**Renombrar el paquete Python** (cambia `mi_proyecto` por lo que quieras):

En PowerShell:
```powershell
# Renombrar la carpeta del módulo
Rename-Item src\ai_workbench_template src\mi_proyecto

# Vaciar los archivos del módulo plantilla
Clear-Content src\mi_proyecto\__init__.py
Clear-Content src\mi_proyecto\system.py
Remove-Item src\mi_proyecto\system.py
```

En Linux/Mac/WSL:
```bash
mv src/ai_workbench_template src/mi_proyecto
echo "" > src/mi_proyecto/__init__.py
rm src/mi_proyecto/system.py
```

**Actualizar `pyproject.toml`** — cambia el nombre del paquete:
```toml
[project]
name = "mi-proyecto"
```

Y la sección de hatchling para que encuentre el nuevo módulo:
```toml
[tool.hatch.build.targets.wheel]
packages = ["src/mi_proyecto"]
```

**Actualizar `config.yaml`** — cambia el nombre del kernel Jupyter:
```yaml
jupyter:
  install_kernel: true
  kernel_name: mi-proyecto
  display_name: "Mi Proyecto AI"
```

Tras limpiar todo, el directorio queda así:
```
mi-proyecto/
├── config.yaml
├── pyproject.toml
├── uv.lock
├── .venv/
├── notebooks/
├── scripts/
│   └── bootstrap.py
└── src/
    └── mi_proyecto/
        └── __init__.py
```

---

## Configuración

Edita `config.yaml` antes de ejecutar el bootstrap:

```yaml
environment:
  platform: auto          # auto | wsl | linux | windows | mac
  python: "3.12"
  extras: [vision, ml, notebook]
  torch: auto             # auto | cpu | cu126 | cu128 | cu129 | skip

jupyter:
  install_kernel: true
  kernel_name: mi-proyecto
  display_name: "Mi Proyecto AI"
```

| Campo | Opciones |
|-------|----------|
| `torch: auto` | Detecta GPU, elige CUDA o CPU solo |
| `torch: cpu` | Fuerza CPU aunque haya GPU |
| `torch: skip` | No instala PyTorch |
| `extras` | `vision`, `ml`, `notebook` en cualquier combinación |

---

## Dependencias incluidas

**Base:** `numpy`, `pydantic`, `pyyaml`, `rich`, `tqdm`, `python-dotenv`

**`vision`:** `opencv-python`, `pillow`, `matplotlib`

**`ml`:** `pandas`, `scikit-learn`, `scipy`, `seaborn`, `transformers`, `datasets`, `huggingface-hub`, `accelerate`, `safetensors`

**`notebook`:** `jupyterlab`, `ipykernel`, `ipywidgets`

> PyTorch no está en `pyproject.toml` intencionalmente — sus wheels CUDA/CPU vienen de índices distintos y el bootstrap lo instala con el backend correcto.

---

## Comandos útiles

```bash
# Verificar instalación
uv run python -c "import numpy, pandas, cv2, sklearn; print('ok')"

# Verificar PyTorch y CUDA
uv run python -c "import torch; print(torch.__version__, '| CUDA:', torch.cuda.is_available())"

# Listar kernels Jupyter
uv run python -m jupyter kernelspec list

# Abrir JupyterLab
uv run jupyter lab

# Reinstalar torch (si cambias de CPU a GPU o cambias de backend)
# Edita config.yaml con el nuevo backend y vuelve a ejecutar:
uv run scripts/bootstrap.py --config config.yaml
```
