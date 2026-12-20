# PythonSTFMR

Paquete en Python para **procesar en lote archivos de mediciones experimentales (`.csv`), detectar errores de lectura, ajustar modelos matemáticos no lineales y generar gráficas y reportes automáticamente**.

Desarrollado en el **Grupo de Investigación SPIN-UNI** (Universidad Nacional de Ingeniería, Lima, Perú).

> [!NOTE]
> **Sobre los datos incluidos:** por tratarse de investigación en curso, las mediciones experimentales reales no se comparten en este repositorio. Se incluye un **generador de datos sintéticos** ([`DatosV2/Frecuencia/data_generator.py`](DatosV2/Frecuencia/data_generator.py)) para demostrar de forma reproducible el paquete real utilizado en el análisis de muestras $\mathrm{Py}(t_{\mathrm{Py}})/\mathrm{W}(3)$.

---

## ¿Qué hace este proyecto?

En laboratorio se generan cientos de archivos `.csv` con mediciones de sensores bajo distintas condiciones. Revisarlos y graficarlos a mano toma días y facilita errores. **PythonSTFMR** automatiza todo el flujo:

- **Carga y orden en lote:** lee automáticamente carpetas de archivos `.csv` junto con sus metadatos (`__info__.json`).
- **Limpieza y control de calidad interactivo:** incluye en [`notebooks/`](notebooks/) los mismos notebooks interactivos (`ipywidgets`) que utilizo en mis análisis reales de tesis para detectar mediciones dañadas, corregir lecturas con signo invertido (campo o voltaje) y registrar cada decisión de forma trazable. La [guía del flujo de limpieza](notebooks/GUIA_LIMPIEZA_V2.md) es la nota operativa que preparé para documentar y recordar paso a paso el proceso al incorporar nuevas muestras.
- **Modelado y semáforo de error:** ajusta curvas no lineales con `scipy` y clasifica automáticamente la calidad de cada ajuste según su error relativo (`OK < 5%`, `REVISAR 5–15%`, `ALTO >= 15%`).
- **Reportes y gráficas reproducibles:** genera figuras listas para publicación (`matplotlib`), tablas en LaTeX y reportes técnicos en Markdown.

### Módulos incluidos en `PythonSTFMR/`

| Módulo | Qué analiza | Estado en esta demo |
| :--- | :--- | :--- |
| **`frequency/`** | Barridos en frecuencia por muestra (`FreqSample`) y análisis global comparativo (`FreqAnalyzer`). | Demo completa con 6 muestras sintéticas. |
| **`power/`** | Barridos en potencia RF (`PowerSample`) para verificar linealidad de la señal. | Código completo incluido (sin datos privados). |
| **`current/`** | Barridos en corriente DC (`CurrentSample`) para evaluar modulación de ancho de línea. | Código completo incluido (sin datos privados). |

---

## Flujo de limpieza y control de calidad

El proceso documentado en [`notebooks/GUIA_LIMPIEZA_V2.md`](notebooks/GUIA_LIMPIEZA_V2.md) divide la auditoría en 6 pasos trazables (todos registran sus decisiones en `__info__.json`):

| Paso | Notebook interactivo | Qué resuelve |
| :---: | :--- | :--- |
| 1 | [`ExploracionRawFullV2.ipynb`](notebooks/ExploracionRawFullV2.ipynb) | Inspecciona la muestra completa y corrige inversiones globales de orientación del campo (`h_inverted`). |
| 2 | [`ExploracionRawSweepV2.ipynb`](notebooks/ExploracionRawSweepV2.ipynb) | Revisa barrido por barrido para corregir voltajes con signo invertido (`v_inverted`) y marcar mediciones dañadas (`broken`). |
| 3 | [`ExploracionAjustesV2.ipynb`](notebooks/ExploracionAjustesV2.ipynb) | Evalúa cada ajuste con un semáforo de error (`OK < 5%`, `REVISAR 5–15%`, `ALTO >= 15%`) y excluye curvas no confiables (`excluded_*`). |
| 4 | [`ExploracionParametrosV2.ipynb`](notebooks/ExploracionParametrosV2.ipynb) | Compara parámetros extraídos (`Vs`, `Va`, `Hr`, `dH`) con y sin curvas excluidas para depurar outliers. |
| 5 | [`ExploracionIgnoradasV2.ipynb`](notebooks/ExploracionIgnoradasV2.ipynb) | Auditoría global de todas las curvas ignoradas (`excluded_*` + `broken`) para reclasificarlas en una sola vista. |
| 6 | [`ExportacionesV2.ipynb`](notebooks/ExportacionesV2.ipynb) | Exporta en lote gráficas, tablas LaTeX y reportes Markdown de todas las muestras limpias. |

---

## Dataset sintético de demostración

El script [`DatosV2/Frecuencia/data_generator.py`](DatosV2/Frecuencia/data_generator.py) genera **6 muestras sintéticas realistas** (`Py6W3` a `Py18W5`, 21 barridos por muestra de `-250 mT` a `+250 mT` entre `6 GHz` y `16 GHz` cada `0.5 GHz`) a partir de parámetros físicos conocidos:

- **Parámetros objetivo (ground truth):** cada muestra tiene su propio `synthetic_ground_truth.json` con $M_{\mathrm{eff}}$, $M_s$, $\alpha$, $\theta_{\mathrm{SHE}}$ y $g$ conocidos (por ejemplo, en `Demo. Py18W5-13dBm`: $M_{\mathrm{eff}} = 950\ \text{kA/m}$, $M_s = 1000\ \text{kA/m}$, $\alpha = 0.012$, $\theta_{\mathrm{SHE}} = -0.13$, $g = 2.08$).
- **Efectos de laboratorio simulados:** ruido gaussiano realista, offset DC aleatorio (10–20% de la amplitud pico-mediana) y deriva lineal sutil con el campo magnético.
- **Errores simulados y clasificación automática** (registrados en `synthetic_ground_truth.json` y `__info__.json`): el generador simula inversión de orientación global del campo (`h_inverted`), inversión de polaridad del voltaje (`v_inverted`), señales saturadas (`excluded_frequencies`), barridos de puro ruido y picos incompletos fuera de ±250 mT (`broken`), dejando de forma automática el resultado típico de limpieza para comparar el antes vs. después y explorar los notebooks sin repetir el trabajo manual.

### Validación sobre `Demo. Py18W5-13dBm` (tras limpieza)

| Parámetro | Valor objetivo (ground truth) | Recuperado (`+H`) | Recuperado (`-H`) |
| :--- | :---: | :---: | :---: |
| $M_{\mathrm{eff}}$ | `950.0 kA/m` | `950.3 kA/m` | `950.6 kA/m` |
| $\alpha$ | `0.0120` | `0.0128` | `0.0126` |
| $\|\theta_{\mathrm{SHE}}\|$ | `0.130` | `0.137` | `0.135` |

---

## Ejemplos de salida (sobre datos sintéticos)

### 1. Ajuste de una señal individual y separación de componentes
![Ajuste sintético](assets/01_synthetic_fit.png)

### 2. Ajuste de tendencia sobre un barrido completo (Kittel y ancho de línea $\alpha$)
![Tendencia por frecuencia](assets/02_synthetic_kittel.png)
![Ajuste de ancho de línea](assets/02b_synthetic_linewidth.png)

### 3. Curva normal vs. errores simulados de laboratorio
![Anomalías sintéticas](assets/03_synthetic_anomalies.png)

### 4. Impacto de la limpieza: antes vs. después (señales crudas y parámetros)
![Antes y después de la limpieza](assets/04_before_after_cleaning.png)
![Parámetros Vs, Va, Hr y dH antes y después](assets/05_before_after_params.png)

---

## Cómo probarlo

```bash
git clone https://github.com/mjpr-3435/PythonSTFMR.git
cd PythonSTFMR
pip install -r requirements.txt
python DatosV2/Frecuencia/data_generator.py   # regenera el dataset sintético (semilla reproducible)
```

- **Probar el flujo interactivo de limpieza y exportación:** abre los notebooks en [`notebooks/`](notebooks/) siguiendo la [guía de limpieza](notebooks/GUIA_LIMPIEZA_V2.md).

Ejemplo mínimo en Python:

```python
from PythonSTFMR.frequency import FreqSample

sample = FreqSample("Demo. Py18W5-13dBm")
sample.visualize.fits(9.0e9, side="+")
sample.visualize.opt_kittel(side="both")
```

---

## Evolución del proyecto (v1 → v2)

- **v1 (`legacy/`):** implementación original escrita manualmente en Jupyter Notebook (`AnalisisFrecuencia.ipynb`), que ya incluía la carga en lote, ajustes no lineales, análisis multi-muestra, visualizaciones y exportación de reportes y tablas en LaTeX.
- **v2 (`PythonSTFMR/` y `notebooks/`):** modularización del paquete, eliminación de banderas redundantes y desarrollo de los notebooks interactivos de limpieza (`ipywidgets`), realizados con apoyo de agentes de IA bajo especificación, supervisión y validación manual de la lógica física y numérica.
- **Generador sintético (`DatosV2/Frecuencia/data_generator.py`):** implementado con apoyo de un agente de IA bajo supervisión directa, utilizando las ecuaciones físicas originales del paquete (`PythonSTFMR/physics.py`) y la especificación de parámetros y artefactos típicos de laboratorio definidos y verificados por el autor (ruido, offset, deriva lineal, inversión de polaridad de campo/voltaje, saturación y picos incompletos).
