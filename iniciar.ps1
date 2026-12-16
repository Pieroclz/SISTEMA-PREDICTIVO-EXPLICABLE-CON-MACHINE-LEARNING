param([switch]$SinInstalar)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if (-not (Test-Path '.venv\Scripts\python.exe')) {
    py -3.12 -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Instala Python 3.12 de 64 bits y vuelve a ejecutar.' }
}
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not $SinInstalar) {
    & $python -m pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) { throw 'Error instalando dependencias. Revisa la conexion a PyPI.' }
} else {
    & $python -c "import fastapi, uvicorn, pydantic, openpyxl, sklearn, numpy, joblib, xgboost, shap, scipy"
    if ($LASTEXITCODE -ne 0) { throw 'Faltan dependencias. Ejecuta iniciar.ps1 sin -SinInstalar.' }
}
if (-not (Test-Path 'artifacts\model.joblib')) { Write-Warning 'Sin modelo local: puedes iniciar y gestionar cuentas/casos ficticios. Predicciones y metricas requieren un modelo autorizado.' }
& $python -m app.auth setup
if ($LASTEXITCODE -ne 0) { throw 'No se pudo configurar el administrador.' }
Write-Host 'Frontend: http://127.0.0.1:8000 | Swagger: http://127.0.0.1:8000/docs'
& $python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
