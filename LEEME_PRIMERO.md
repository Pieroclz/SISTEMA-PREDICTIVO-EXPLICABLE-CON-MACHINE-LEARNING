# CardioControl HTA 6.2 — edición para GitHub

1. Instala Python 3.12 de 64 bits, VS Code y Git.
2. Extrae el ZIP y abre la carpeta que contiene README.md e iniciar.ps1.
3. Ejecuta en PowerShell: `powershell -ExecutionPolicy Bypass -File .\iniciar.ps1`.
4. Crea tu administrador (sin contraseña predeterminada) y abre http://127.0.0.1:8000.
5. Puedes gestionar cuentas y casos ficticios sin instalar el modelo. La predicción requiere preparar tu modelo de confianza con datos autorizados; ver README.md.
6. Para publicar: sigue docs/SUBIR_A_GITHUB.md. Se recomienda iniciar con visibilidad privada, no copiar datos privados a esta carpeta y no versionar artefactos locales.

Esta edición no incluye padrones, documentos privados, bases SQLite, modelos entrenados con datos reales ni métricas de pacientes. El material de investigación se conserva fuera de Git.
