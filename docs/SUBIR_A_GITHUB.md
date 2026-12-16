# Publicar CardioControl en GitHub

**Nombre recomendado:** `CardioControl-HTA`

**Descripción:** Sistema web de investigación para el seguimiento de la presión arterial mediante Machine Learning explicable, FastAPI y control de acceso por roles.

**Topics:** `machine-learning`, `fastapi`, `python`, `healthcare`, `hypertension`, `explainable-ai`, `shap`, `random-forest`, `xgboost`, `sqlite`, `rbac`, `thesis-project`.

## Antes de publicar

1. Crear un repositorio **privado** en GitHub. No seleccionar README, .gitignore ni licencia al crearlo: estos archivos ya están preparados (la licencia queda pendiente de autorización).
2. Descomprimir el paquete limpio, entrar en la carpeta que contiene `README.md` y abrir la terminal de VS Code.
3. Revisar el código y la captura de inicio de sesión con el responsable institucional antes de hacer público el repositorio. Esta edición no adjunta resultados del estudio, el padrón ni el modelo. No copiar datos privados a la carpeta que se subirá.

## Comandos

```powershell
git --version
git init
git branch -M main
git add .
git status --short
git diff --cached --stat
```

Comprobar que no aparezcan Excel, SQLite, `.venv`, `artifacts/`, modelos ni credenciales. Si Git no tiene configurado el nombre y correo, configurar con los valores propios (se puede usar el correo noreply de GitHub):

```powershell
git config user.name "Tu nombre"
git config user.email "TU_CORREO_DE_GITHUB"
git commit -m "Initial commit: CardioControl HTA v6.2"
git remote add origin https://github.com/TU_USUARIO/CardioControl-HTA.git
git push -u origin main
```

Reemplazar `TU_USUARIO` por el nombre real de GitHub. Si solicita autenticación, completar el flujo de Git Credential Manager o usar un método autorizado de GitHub. Nunca incluir un token en la URL del repositorio ni en los archivos. Esta guía supone un repositorio remoto nuevo y vacío.

El README aparecerá automáticamente en la página principal del repositorio. En About se puede añadir la descripción y los topics indicados. GitHub Actions ejecutará las pruebas cuando se haga push, si Actions está habilitado.

Conservar el ZIP privado original y los artefactos de entrenamiento en un lugar privado. Para trabajar localmente, copiar el modelo propio de confianza y el informe a `artifacts/` (ya ignorado por Git). La base SQLite anterior no es necesaria para comenzar una nueva instalación.
