# CardioControl HTA · versión 6.0

Sistema predictivo explicable con Machine Learning para el seguimiento del control de la presión arterial en pacientes hipertensos de atención primaria, Amazonas, 2027.

## Inicio en Windows

1. Detén el servidor anterior con Ctrl+C. Si actualizas la v5, copia primero la carpeta completa, especialmente `artifacts/research.sqlite3`. Descomprime la actualización dentro de la carpeta que contiene `iniciar.ps1`. No borres `.venv` ni `artifacts`.
2. Abre esa carpeta en VS Code y ejecuta `powershell -ExecutionPolicy Bypass -File .\iniciar.ps1 -SinInstalar` si las dependencias de v5 ya están instaladas en su entorno virtual. Si faltan dependencias, ejecuta `powershell -ExecutionPolicy Bypass -File .\iniciar.ps1` (necesita conexión a PyPI). Usa Python 3.12 de 64 bits. En instalación nueva, emplea el ZIP completo.
3. En el primer arranque se pedirá el nombre de administrador (Enter para `admin`), su contraseña de mínimo 12 caracteres y la confirmación. La contraseña no se muestra al escribir. No existen contraseñas predeterminadas ni cuentas demo preinstaladas. Si ya hay un administrador activo, se omite esta configuración.
4. Abre http://127.0.0.1:8000. Inicia sesión con tu cuenta. No necesitas HTA_API_KEY.
5. Desde **Gestión de usuarios**, crea una cuenta `medico` y una cuenta `usuario` con contraseñas diferentes. Comunica las contraseñas en privado. Cada titular puede cambiarlas desde el encabezado. Para probar, usa casos ficticios.

## Roles y permisos

| Función | Administrador | Médico | Usuario |
|---|---|---|---|
| Panel de métricas y predicción explicable | Sí | Sí | No |
| Crear casos anónimos | Sí | Sí | No |
| Consultar casos e historial | Todos | Solo propios/asignados | Solo asignados |
| Asignar casos a médico/usuario | Sí | No | No |
| Eliminar casos | Sí | No | No |
| Evaluación de tesis y SUS (registro del investigador) | Sí | No | No |
| Gestionar cuentas, roles y estado | Sí | No | No |
| Cambiar su contraseña y cerrar sesión | Sí | Sí | Sí |

El rol `usuario` representa un consultante/paciente autorizado en este prototipo; no puede generar estimaciones ni ver datos de otros usuarios. Un médico puede analizar casos ficticios o anónimos y guarda sus casos bajo su propia cuenta. El administrador puede asignar cada caso a un médico y a un usuario desde Casos anónimos > Asignar. Las asignaciones otorgan acceso de lectura al usuario y acceso de lectura/análisis al médico. El médico no modifica asignaciones ni elimina casos. La evaluación de tesis queda a cargo del investigador administrador (incluido el registro de fichas y SUS); no se ha creado un flujo de captura ciega por participante. Si el diseño del estudio requiere ese flujo, deberá implementarse y validarse antes del trabajo de campo.

## Seguridad y base de datos

`app/auth.py` gestiona login, contraseñas con hash scrypt y sal única, tokens aleatorios opacos con hash en SQLite y expiración de 8 horas. Las sesiones se revocan al cerrar sesión, cambiar contraseña, modificar el rol o desactivar la cuenta. Los tokens del frontend solo se conservan en memoria (recargar la página pide iniciar sesión). Hay limitación de intentos por IP en el proceso local. Las rutas protegidas verifican roles del lado del servidor; la interfaz oculta módulos no autorizados. No se admite la clave común de v5 como alternativa.

`app/storage.py` añade las tablas `users`, `sessions` y las columnas `medico_id` y `usuario_id` a `cases`, sin eliminar registros de v5. Los casos antiguos quedan sin asignar y visibles solo al administrador hasta asignarlos explícitamente. Si una cuenta cambia de rol, se retiran sus asignaciones. La desactivación impide acceso mientras esté inactiva; reactivarla conserva las asignaciones anteriores, salvo que se hayan cambiado. No hay eliminación física de cuentas desde la interfaz. Los archivos SQLite y el modelo deben mantenerse privados. El acceso local al archivo SQLite queda fuera de RBAC de la API: protege los permisos del sistema operativo. No hay cifrado de base de datos ni auditoría integral, HTTPS, MFA o gestión de consentimiento. No desplegar en Internet ni usar datos personales reales sin controles adicionales y autorización. El servidor escucha únicamente en 127.0.0.1.

## Swagger

En http://127.0.0.1:8000/docs, ejecuta POST `/api/auth/login` con el usuario y la contraseña. Copia `access_token`, pulsa Authorize y pega el token (sin prefijo Bearer en el cuadro de Swagger). La API devuelve 401 si la sesión es inválida y 403 cuando el rol no permite la operación. Documentación y estado de salud son públicos, pero los datos y las acciones están protegidos. El logout revoca el token correspondiente.

## Machine Learning y tesis

Se conserva el modelo entrenado de v5 (no se reentrenó al implementar los roles). AUC-ROC 74.68 %, sensibilidad 64.44 % en la prueba exploratoria de 2025; no alcanza la meta del 70 % y falta validación independiente. Hoja 2026 excluida por fechas inconsistentes. La aplicación es exclusivamente un prototipo académico, no un diagnóstico ni herramienta asistencial. No se incluyen padrón original ni bases SQLite con datos personales. El ZIP completo incluye el modelo entrenado y métricas; la actualización solo incluye código y documentación, y conserva tus artefactos.

## Pruebas

`python -m unittest discover -s tests -v` desde la raíz (con el entorno virtual activo). Se probaron autorización, acceso por asignación, login, logout, cambio de contraseña, migración de una base anterior y regresión de predicción/investigación. Se verificó en Chromium el inicio de sesión, creación de cuentas, predicción con un caso ficticio, guardado, asignación y consulta de usuario usando un puente de prueba a FastAPI (no instalación real en Windows).
