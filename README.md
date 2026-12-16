# CardioControl HTA

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white) ![FastAPI](https://img.shields.io/badge/FastAPI-REST-009688?logo=fastapi&logoColor=white) ![Scikit-learn](https://img.shields.io/badge/Scikit--learn-ML-F7931E?logo=scikitlearn&logoColor=white) ![SQLite](https://img.shields.io/badge/SQLite-Database-003B57?logo=sqlite&logoColor=white) ![Estado](https://img.shields.io/badge/Estado-Prototipo%20acad%C3%A9mico-64748b)

**Sistema predictivo explicable con Machine Learning para el seguimiento del control de la presión arterial en pacientes hipertensos de atención primaria, Amazonas, 2027.**

CardioControl HTA es una aplicación web de investigación que analiza los controles históricos de presión arterial para estimar el riesgo de no control en el siguiente registro. Integra modelos de aprendizaje automático, explicabilidad de predicciones, gestión de casos anónimos y autenticación por roles.

> **Edición de código para GitHub — v6.2.** No incluye datos sanitarios, documentos privados, bases de datos, modelos entrenados ni resultados individuales o agregados de pacientes. Se distribuye el código del sistema y sus pruebas con datos ficticios. El material de investigación se gestiona de forma local y autorizada.

> **Uso exclusivo de investigación.** Prototipo académico no validado clínicamente. No debe utilizarse para diagnóstico, tratamiento ni decisiones asistenciales.

## Novedades de v6.2

- Módulo de importación histórica en SQLite, con trazabilidad de observaciones, detección de lecturas duplicadas y exclusión de conflictos.
- Importador de cortes mensuales compatible con las fuentes de la investigación; el esquema está documentado en [DATOS.md](docs/DATOS.md). No se distribuyen las fuentes.
- Entrenamiento con controles depurados mediante `app.train --historical-db`, validación por paciente y explicabilidad de predicciones.
- Panel de base histórica y API restringida a los roles administrador y médico.
- Inicio sin modelo para explorar autenticación, gestión de cuentas y casos ficticios. Las predicciones y las métricas del modelo requieren un modelo compatible de procedencia confiable.

## Vista del sistema

![Inicio de sesión de CardioControl](docs/img/login.png)

Captura ilustrativa de la versión 6.0, con formulario vacío y sin datos de pacientes.

## Funcionalidades

- Panel de indicadores, tendencias mensuales y distribución de controles.
- Registro de presión sistólica (PAS), diastólica (PAD) e historial de mediciones.
- Predicción del siguiente control registrado y explicación de los factores del modelo mediante SHAP para modelos de árboles.
- Comparación de regresión logística, Random Forest y XGBoost, con configuraciones balanceadas y no balanceadas según el algoritmo.
- Calibración interna, selección de umbral mediante validación cruzada agrupada y visualización de métricas.
- Gestión de casos anónimos, asignaciones y acceso por roles.
- Registro de preprueba, posprueba, cronómetro, cuestionario SUS y análisis Wilcoxon exploratorio por profesional.
- API REST documentada con Swagger y almacenamiento local SQLite.

## Roles y permisos

| Funcionalidad | Administrador | Médico | Usuario |
| --- | :---: | :---: | :---: |
| Iniciar sesión y cambiar su contraseña | Sí | Sí | Sí |
| Panel de indicadores y métricas | Sí | Sí | No |
| Crear casos y ejecutar predicciones | Sí | Sí | No |
| Consultar historial | Todos | Propios/asignados | Asignados |
| Asignar y eliminar casos | Sí | No | No |
| Gestionar cuentas y roles | Sí | No | No |
| Registrar evaluaciones de tesis y SUS | Sí | No | No |

El rol usuario representa al consultante autorizado. La API verifica los permisos y las asignaciones, independientemente de los módulos visibles en el frontend.

## Tecnologías

| Componente | Tecnología |
| --- | --- |
| Backend | Python, FastAPI, Pydantic, Uvicorn |
| Frontend | HTML5, CSS3 y JavaScript |
| Datos | OpenPyXL, NumPy, SQLite |
| Machine Learning | Scikit-learn, XGBoost, Joblib |
| Explicabilidad | SHAP y contribuciones de regresión logística |
| Seguridad | Scrypt, tokens de sesión, RBAC |
| Pruebas | unittest, FastAPI TestClient, HTTPX |

## Arquitectura

```mermaid
flowchart TD
    U[Administrador / Médico / Usuario] --> F[Frontend HTML CSS JS]
    F --> A[FastAPI REST]
    A --> R[Autenticación y autorización RBAC]
    R --> D[(SQLite local)]
    R --> M[Predicción y explicación]
    R --> E[Evaluación de tesis]
    E --> D
    X[Excel local autorizado] --> P[Procesamiento de controles]
    P --> T[Entrenamiento y validación agrupada]
    T --> J[Modelo y métricas locales]
    J --> M
```

```text
CardioControl_HTA/
├── app/
│   ├── historical.py    # Importación y auditoría histórica
│   ├── auth.py          # Autenticación, roles y sesiones
│   ├── data.py          # Lectura, limpieza y características
│   ├── main.py          # API y servidor del frontend
│   ├── model.py         # Inferencia, calibración y explicaciones
│   ├── research.py      # Casos y evaluación de tesis
│   ├── storage.py       # SQLite y migración
│   └── train.py         # Entrenamiento y validación
├── frontend/            # HTML, CSS, JavaScript e imágenes
├── tests/               # Pruebas automatizadas
├── docs/                # Capturas y documentación
├── artifacts/           # Se crea localmente; excluido de Git
├── ejemplo_prediccion.json
├── iniciar.ps1
├── requirements.txt
├── .gitignore
└── README.md
```

## Instalación local

Requisitos: Python 3.12 de 64 bits, Git (si se clona el repositorio) y conexión a PyPI para instalar las dependencias. No es necesario instalar Node.js. Ejecutar los comandos desde la carpeta que contiene `requirements.txt`.

### Windows (PowerShell)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### Linux / macOS

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

### Preparar el modelo local

Esta edición no incluye el padrón ni el modelo entrenado. Puedes iniciar el sistema sin modelo para explorar sus módulos de gestión. El propietario del proyecto puede recuperar **su propio modelo de confianza** (`model.joblib`) y sus métricas (`metrics.json`) desde la carpeta `artifacts/` de su instalación original, copiarlos a `artifacts/` de este proyecto y mantenerlos fuera de Git. Joblib puede ejecutar código al cargar artefactos: nunca cargar modelos de fuentes no confiables.

Alternativamente, entrenar con un Excel local autorizado que cumpla la estructura descrita en [el formato de datos](docs/DATOS.md):

```powershell
# Windows: sustituir por la ruta local del Excel autorizado
.\.venv\Scripts\python.exe -m app.train --excel "data/PADRON DNT MR LONGAR.xlsx"
```

```bash
# Linux / macOS
.venv/bin/python -m app.train --excel "/ruta/padron.xlsx"
```

Para reconstruir la base histórica desde los archivos autorizados, siguiendo la estructura del importador:

```powershell
.\.venv\Scripts\python.exe -m app.historical
.\.venv\Scripts\python.exe -m app.train --historical-db artifacts/historico.sqlite3
```

El entrenamiento crea `artifacts/model.joblib` y `artifacts/metrics.json`. No se deben versionar. La base histórica también es privada. Sin un modelo compatible se pueden iniciar la interfaz y la API, gestionar usuarios/casos ficticios y ejecutar pruebas; las predicciones y métricas no estarán disponibles hasta instalarlo. Reinicia el servidor tras cargar el modelo.

### Crear el administrador e iniciar

En Windows, para instalar y arrancar por primera vez (PowerShell, dentro de la carpeta del README):

```powershell
powershell -ExecutionPolicy Bypass -File .\iniciar.ps1
```

Cuando las dependencias ya estén instaladas:

```powershell
powershell -ExecutionPolicy Bypass -File .\iniciar.ps1 -SinInstalar
```

O ejecutar manualmente (Windows):

```powershell
.\.venv\Scripts\python.exe -m app.auth setup
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

En Linux / macOS:

```bash
.venv/bin/python -m app.auth setup
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

En la primera ejecución, el asistente solicita el nombre del administrador y una contraseña de al menos 12 caracteres. No existen credenciales predeterminadas. SQLite se crea automáticamente. Abrir:

- **Aplicación:** http://127.0.0.1:8000
- **Swagger:** http://127.0.0.1:8000/docs
- **Estado de la API:** http://127.0.0.1:8000/health

Desde Gestión de usuarios se crean las cuentas de médico y usuario. Desde Casos anónimos se realizan las asignaciones. Para pruebas funcionales, utilizar únicamente el ejemplo ficticio de la interfaz o `ejemplo_prediccion.json`.

## Modelo predictivo

La variable objetivo es el estado de control en la **siguiente medición registrada** (no necesariamente el siguiente mes):

- Clase 0: PAS inferior a 140 y PAD inferior a 90 mmHg.
- Clase 1: PAS mayor o igual a 140 o PAD mayor o igual a 90 mmHg.

Es un criterio operativo de etiquetado de esta investigación, no una recomendación clínica individual.

### Variables de entrada (20 características)

| Grupo | Características |
| --- | --- |
| Demográficas | Edad, indicador de edad desconocida, sexo femenino, sexo masculino |
| Control actual | PAS, PAD, presión de pulso, presión arterial media estimada |
| Comparación con el control anterior | Cambio de PAS, cambio de PAD, disponibilidad de control previo, meses desde el control previo |
| Historial | Media PAS y PAD de los últimos tres controles, desviación PAS y PAD, número de controles previos, proporción previa de no control, tendencia mensual PAS y PAD |

El procesamiento utiliza solo datos hasta el control actual; no incluye el siguiente control entre las características. Se comparan seis configuraciones de modelos y se selecciona el mayor AUC-ROC fuera de pliegue en entrenamiento. La imputación y la calibración se realizan por grupos de paciente; el umbral se elige dentro de entrenamiento con una meta de sensibilidad de al menos 70 % en validación, no en prueba.

### Evaluación y alcance

El entrenamiento local genera métricas de sensibilidad, especificidad, exactitud, F1, valor predictivo positivo y AUC-ROC, curvas ROC, matriz de confusión e indicadores de calibración. Compara el modelo con la última presión arterial y estima intervalos mediante bootstrap agrupado por paciente.

Los resultados de investigación y el modelo derivado de datos reales no se distribuyen en este repositorio. La meta de sensibilidad del 70 % se utiliza en la validación interna; no garantiza rendimiento en prueba. Se requiere evaluación independiente y trabajo de campo antes de afirmar eficacia o utilidad asistencial. DeLong clásico se incluye como referencia exploratoria y no corrige la dependencia de mediciones repetidas.

## Variables de investigación

| Variable | Dimensión | Indicador |
| --- | --- | --- |
| Independiente: sistema predictivo explicable con ML | Desempeño predictivo | I1: Sensibilidad; I2: AUC-ROC |
| Independiente | Usabilidad | I3: Puntaje SUS |
| Dependiente: seguimiento del control de la presión arterial | Exactitud de identificación | I4: Sensibilidad del personal; I5: Valor predictivo positivo |
| Dependiente | Oportunidad de identificación | I6: Tiempo de identificación por paciente |

Los indicadores del personal se registran mediante formularios de investigación; el cronómetro permite medir tiempos y se calcula Wilcoxon por profesional emparejado, con diferencias positivas orientadas hacia la hipótesis. SUS se compara con 68 mediante Wilcoxon sobre las diferencias. No constituyen resultados de eficacia por sí mismos. El flujo actual no es una captura ciega por participante: el evaluador administra la verdad de referencia y debe evitar mostrársela al participante. Ver [auditoría y protocolo](docs/VALIDACION_TESIS.md).

## API REST

| Método | Ruta | Acceso |
| --- | --- | --- |
| GET | `/health` | Público |
| POST | `/api/auth/login` | Público |
| GET | `/api/auth/me` | Autenticado |
| POST | `/api/auth/logout`, `/api/auth/password` | Autenticado |
| GET | `/metrics` | Admin, médico |
| GET | `/api/historico` | Admin, médico |
| POST | `/predict` | Admin, médico |
| GET / POST | `/api/cases` | Lectura según asignación; escritura admin/médico |
| PATCH | `/api/cases/{case_id}/assignment` | Admin |
| DELETE | `/api/cases/{case_id}` | Admin |
| GET / POST | `/api/admin/users` | Admin |
| PATCH | `/api/admin/users/{uid}` | Admin |
| POST | `/api/assessments`, `/api/sus` | Admin |
| GET | `/api/research` | Admin |

En Swagger, ejecutar `POST /api/auth/login`, copiar el `access_token` y usar **Authorize**. Los endpoints protegidos requieren `Authorization: Bearer <token>`. No compartir tokens ni contraseñas.

## Pruebas

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

```bash
.venv/bin/python -m unittest discover -s tests -v
```

Las pruebas usan datos sintéticos, modelos temporales y bases de prueba. Cubren la generación de características, inferencia, explicación, persistencia, migración, permisos y estadísticas. La instalación recomendada es Python 3.12. GitHub Actions ejecuta las pruebas con esa versión en cada push o pull request.

## Seguridad y privacidad

- Contraseñas con hash Scrypt y sal aleatoria, sesiones opacas con expiración de ocho horas y revocación de sesiones.
- Control de acceso y asignaciones comprobados en el servidor, limitación local de intentos de login.
- Los tokens del frontend permanecen en memoria. El servidor escucha en localhost.
- No se implementan HTTPS, MFA, cifrado de SQLite, auditoría integral ni gestión de consentimiento. No exponer en Internet o utilizar datos reales sin controles adicionales y autorización.
- No subir Excel de pacientes, bases SQLite, tokens, modelos, exportaciones clínicas ni capturas con información identificable. Revisar también las métricas agregadas antes de publicarlas.

Consultar [SECURITY.md](SECURITY.md) para más información. El archivo `.gitignore` reduce el riesgo de publicar archivos locales, pero no elimina archivos que ya hayan sido versionados.

## Autor y contexto académico

**Piero Fabrizio Cruz Laos** — Ingeniería de Sistemas.

Proyecto de investigación: *Sistema predictivo explicable con Machine Learning para el seguimiento del control de la presión arterial en pacientes hipertensos de atención primaria, Amazonas, 2027.*

## Licencia

No se ha asignado una licencia de distribución al código. Confirmar los derechos del proyecto y las autorizaciones institucionales antes de elegir una licencia o hacer público el repositorio. Las dependencias mantienen sus propias licencias.
