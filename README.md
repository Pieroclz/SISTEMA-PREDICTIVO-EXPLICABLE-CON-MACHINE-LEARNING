# CardioControl HTA

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white) ![FastAPI](https://img.shields.io/badge/FastAPI-REST-009688?logo=fastapi&logoColor=white) ![Scikit-learn](https://img.shields.io/badge/Scikit--learn-ML-F7931E?logo=scikitlearn&logoColor=white) ![SQLite](https://img.shields.io/badge/SQLite-Database-003B57?logo=sqlite&logoColor=white) ![Estado](https://img.shields.io/badge/Estado-Prototipo%20acad%C3%A9mico-64748b)

**Sistema predictivo explicable con Machine Learning para el seguimiento del control de la presión arterial en pacientes hipertensos de atención primaria, Amazonas, 2027.**

CardioControl HTA es una aplicación web de investigación que analiza los controles históricos de presión arterial para estimar el riesgo de no control en el siguiente registro. Integra modelos de aprendizaje automático, explicabilidad de predicciones, gestión de casos anónimos y autenticación por roles.

> **Uso exclusivo de investigación.** El modelo no está validado clínicamente. No debe utilizarse para diagnóstico, tratamiento ni decisiones asistenciales. Este repositorio no distribuye datos de pacientes, bases de datos locales ni modelos entrenados con datos privados.

## Vista del sistema

| Inicio de sesión | Predicción explicable |
| --- | --- |
| ![Inicio de sesión](docs/img/login.png) | ![Predicción con un caso ficticio](docs/img/prediccion.png) |

Capturas de la versión 6.0 con una cuenta de demostración y un caso ficticio. Las imágenes médicas son ilustrativas.

## Funcionalidades

- Panel de indicadores, tendencias mensuales y distribución de controles.
- Registro de presión sistólica (PAS), diastólica (PAD) e historial de mediciones.
- Predicción del siguiente control registrado y explicación de los factores del modelo mediante SHAP para modelos de árboles.
- Comparación de regresión logística, Random Forest y XGBoost, con configuraciones balanceadas y no balanceadas según el algoritmo.
- Calibración interna, selección de umbral mediante validación cruzada agrupada y visualización de métricas.
- Gestión de casos anónimos, asignaciones y acceso por roles.
- Registro de preprueba, posprueba y cuestionario SUS para la investigación.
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

El repositorio contiene el código de entrenamiento, pero no el padrón original ni el modelo derivado. El propietario del proyecto puede recuperar **su propio modelo de confianza** (`model.joblib`) y sus métricas (`metrics.json`) desde la carpeta `artifacts/` de su instalación original, copiarlos a `artifacts/` de este proyecto y mantenerlos fuera de Git. Joblib puede ejecutar código al cargar artefactos: nunca cargar modelos de fuentes no confiables.

Alternativamente, entrenar con un Excel local autorizado que cumpla la estructura descrita en [el formato de datos](docs/DATOS.md):

```powershell
# Windows: sustituir por la ruta local del Excel autorizado
.\.venv\Scripts\python.exe -m app.train --excel "C:\ruta\padron.xlsx"
```

```bash
# Linux / macOS
.venv/bin/python -m app.train --excel "/ruta/padron.xlsx"
```

El entrenamiento crea `artifacts/model.joblib` y `artifacts/metrics.json`. No se deben versionar. Sin un modelo compatible se pueden ejecutar las pruebas, pero las predicciones y métricas del modelo no estarán disponibles.

### Crear el administrador e iniciar

En Windows, con las dependencias instaladas y el modelo preparado:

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

### Resultados exploratorios históricos (2025)

Los siguientes indicadores agregados corresponden al modelo original conservado en la versión 6.0, según el informe de métricas del proyecto recibido. No se incluyen los registros individuales ni se reentrenó el modelo para preparar este repositorio.

| Indicador | Random Forest balanceado | Línea base: última presión |
| --- | ---: | ---: |
| AUC-ROC | 74.68 % | 70.52 % |
| Sensibilidad | 64.44 % | 53.33 % |
| Especificidad | 75.15 % | 86.06 % |
| Exactitud | 72.86 % | 79.05 % |
| Valor predictivo positivo | 41.43 % | 51.06 % |
| F1-score | 50.43 % | 52.17 % |

La sensibilidad de prueba no alcanza la meta del 70 %. La diferencia de AUC no ha demostrado superioridad estadística (el IC95 % bootstrap agrupado incluye cero). El conjunto de prueba ya se consultó en versiones anteriores; se requiere una evaluación independiente. La hoja 2026 quedó excluida por fechas inconsistentes. La usabilidad SUS y la evaluación del personal aún requieren trabajo de campo. La publicación de agregados también debe estar autorizada por la institución responsable de los datos.

## Variables de investigación

| Variable | Dimensión | Indicador |
| --- | --- | --- |
| Independiente: sistema predictivo explicable con ML | Desempeño predictivo | I1: Sensibilidad; I2: AUC-ROC |
| Independiente | Usabilidad | I3: Puntaje SUS |
| Dependiente: seguimiento del control de la presión arterial | Exactitud de identificación | I4: Sensibilidad del personal; I5: Valor predictivo positivo |
| Dependiente | Oportunidad de identificación | I6: Tiempo de identificación por paciente |

Los indicadores del personal se registran mediante formularios de investigación; no constituyen resultados de eficacia por sí mismos. El flujo actual no es una captura ciega por participante.

## API REST

| Método | Ruta | Acceso |
| --- | --- | --- |
| GET | `/health` | Público |
| POST | `/api/auth/login` | Público |
| GET | `/api/auth/me` | Autenticado |
| POST | `/api/auth/logout`, `/api/auth/password` | Autenticado |
| GET | `/metrics` | Admin, médico |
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

Las pruebas usan datos sintéticos, modelos temporales y bases de prueba. Cubren la generación de características, inferencia, explicación, persistencia, migración y permisos. Al preparar este repositorio se ejecutaron las cinco pruebas con éxito en Linux/Python 3.13 y las dependencias fijadas; la instalación recomendada sigue siendo Python 3.12. El flujo de GitHub Actions incluido permite volver a verificarlas con Python 3.12.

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
