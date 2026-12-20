# Guía de limpieza y notebooks V2 (`DatosV2`)

> [!NOTE]
> **Contexto rápido (para lectores fuera de física):** este flujo resuelve un problema clásico de **calidad de datos y auditoría** sobre señales reales de laboratorio:
> - Cada archivo `.csv` es una serie de medición de sensor (campo magnético $H$ vs. voltaje $V$).
> - `h_inverted` y `v_inverted` registran correcciones trazables de signo/polaridad del sensor.
> - `Broken` separa mediciones corruptas/inservibles de `excluded_*` (curvas dañadas excluidas del ajuste), siempre con motivo documentado en `__info__.json`.
> - `RMSE rel.` funciona como semáforo de calidad del ajuste no lineal (`OK < 5%`, `REVISAR 5–15%`, `ALTO >= 15%`).

## 1. Para qué sirve cada notebook

| Notebook | Propósito | Qué archivos puede modificar |
| :--- | :--- | :--- |
| [ExploracionRawFullV2.ipynb](ExploracionRawFullV2.ipynb) | Inspeccionar `raw_full` por muestra (con eje $H$ simétrico y vista `0 mA y vecinos` en Corriente) y corregir polaridad global de campo $H \to -H$ para que el signo de $\theta_{\mathrm{SHE}}$ coincida con la convención reportada en barridos con $H > 0$, considerando las barras a $45^\circ$ vs $135^\circ$. | CSVs (`Field (T) *= -1`) y `h_inverted` en `__info__.json` solo al pulsar **Multiplicar H por -1**. |
| [ExploracionRawSweepV2.ipynb](ExploracionRawSweepV2.ipynb) | Revisar barrido por barrido (`✅` incluida, `❌` excluida, `⛔` broken) sobre el fondo de los incluidos (`alpha=0.3`), marcar datos rotos (`Broken`) con razón y corregir desfases de 180° del lock-in ($V \to -V$). | `broken` y `v_inverted` en `__info__.json`, y `Vstfmr (V) *= -1` en el CSV del barrido al pulsar **Multiplicar V por -1**. |
| [ExploracionAjustesV2.ipynb](ExploracionAjustesV2.ipynb) | Evaluar los ajustes `fit_stfmr` (incluidos y excluidos, sin `broken`), revisar semáforo de `RMSE` (`OK < 5%`, `REVISAR 5–15%`, `ALTO >= 15%`), marcar ajustes dudosos (`excluded_*`) y anotar casos en `lista_ajustes.txt`. | `lista_ajustes.txt` (IDs y notas con `::`), y `excluded_*` en `__info__.json` si se cambia `Incluido` / `Razón`. |
| [ExploracionParametrosV2.ipynb](ExploracionParametrosV2.ipynb) | Ver las 5 gráficas de parámetros (`Vs`, `Va`, `Vs/Va`, `Hr`, `dH`) por muestra, alternando entre `Solo incluidas` e `Incluidas + Excluidas` (con colores/marcadores distintos) para mover puntos entre `Incluida` y `Excluida`. | `excluded_*` en `__info__.json` al cambiar `Incluido` / `Guardar razón`. |
| [ExploracionIgnoradasV2.ipynb](ExploracionIgnoradasV2.ipynb) | Auditoría global en una sola lista de todas las curvas ignoradas (`excluded_*` + `broken`) con su intento de `fit_stfmr` superpuesto, para reclasificar entre `Incluida`, `Excluida` y `Broken`. | Mueve claves entre `excluded_*` y `broken` (o las restaura a incluidas) en `__info__.json`. |
| [ExportacionesV2.ipynb](ExportacionesV2.ipynb) | Re-exportar de forma selectiva o completa gráficas (`plots/`), tablas `LaTeX`, reportes `resumen_optimizacion.md`, resumen global `FreqAnalyzer` y `DatosV2/resumen_raw_full.md`, con progreso en vivo por muestra, gráfica y PDF. | `plots/`, `.latex/`, `resumen_optimizacion.md`, `resumen_frecuencia.md` y `DatosV2/resumen_raw_full.md`. |

---

## 2. Flujo recomendado para una muestra nueva

### Paso 1. Preparar carpeta y `__info__.json`
Ubicar los `.csv` crudos dentro de `DatosV2/{Frecuencia,Potencia,Corriente}/<NombreMuestra>/` y crear su `__info__.json` con las claves estándar:
- `h_inverted`: `false`
- `excluded_frequencies` / `excluded_powers` / `excluded_currents`: `{}` (diccionario `{clave: "razón"}`)
- `v_inverted`: `[]`

La polaridad de las muestras se normaliza para que $V_A$ sea positivo; ya no se guarda en `__info__.json`. Los ajustes usan caso 1 para frecuencia y potencia, y caso 2 para corriente.

*(Conservar siempre una copia sin tocar en `Datos/` como respaldo original.)*

### Paso 2. Verificar orientación del campo ($H \to -H$)
Abrir [ExploracionRawFullV2.ipynb](ExploracionRawFullV2.ipynb):
1. Revisar la muestra en `raw_full` (o `Solo 0 mA y vecinos` en Corriente).
2. Confirmar que el lado positivo y negativo de $\mu_0 H$ estén en la orientación esperada para que el signo de $\theta_{\mathrm{SHE}}$ coincida con la convención reportada en el barrido con $H > 0$, teniendo en cuenta las barras con ángulo de $45^\circ$ vs $135^\circ$ (el eje simétrico facilita detectar si solo se midió un lado o si el barrido quedó invertido).
3. Si el campo está invertido en toda la muestra, pulsar **Multiplicar H por -1** (actualiza los CSVs y deja `h_inverted: true`).

### Paso 3. Revisar barrido por barrido ($V \to -V$ y datos rotos `Broken`)
Abrir [ExploracionRawSweepV2.ipynb](ExploracionRawSweepV2.ipynb):
1. Recorrer los barridos de la muestra sobre el fondo de las curvas incluidas.
2. Si un barrido puntual tiene la señal invertida por desfase de 180° del lock-in respecto al resto de la muestra, pulsar **Multiplicar V por -1** (invierte `Vstfmr (V)` en ese CSV y lo registra en `v_inverted`).
3. Si una medición está rota o inservible (lectura en $H = 0$, offset disparado, saturada, pico incompleto o puro ruido), marcar **Broken**, escribir una razón clara y pulsar **Guardar razón**.

### Paso 4. Revisar la calidad de los ajustes (`fit_stfmr` y `excluded_*`)
Abrir [ExploracionAjustesV2.ipynb](ExploracionAjustesV2.ipynb):
1. Filtrar por la muestra nueva y recorrer sus ajustes (`+` y `-`).
2. Vigilar el semáforo de `RMSE rel.` ($\mathrm{RMSE} / (|V_S| + |V_A|)$):
   - `< 5%`: `OK`
   - `5% – 15%`: `REVISAR`
   - `>= 15%`: `ALTO`
3. También revisar físicamente si hay mínimos locales espurios ($\Delta H \ll 0.5\ \mathrm{mT}$ con $|V_S|$ enorme), caídas abruptas de amplitud o saturación de potencia.
4. Desmarcar **Incluido** (pasa a `excluded_*` con su razón) o agregar los casos dudosos a `lista_ajustes.txt` y documentar su nota en la **Sección 3**.

### Paso 5. Auditoría global de curvas ignoradas (`excluded_*` + `broken`)
Abrir [ExploracionIgnoradasV2.ipynb](ExploracionIgnoradasV2.ipynb):
1. Revisar en una sola lista todas las curvas ignoradas junto con su intento de `fit_stfmr` superpuesto.
2. Reclasificar libremente cualquier curva entre `Incluida`, `Excluida` (`excluded_*`) y `Broken` (`broken`) y ajustar su razón si hace falta.

### Paso 6. Exportar reportes, gráficas y LaTeX
Abrir [ExportacionesV2.ipynb](ExportacionesV2.ipynb):
1. Exportar la muestra (o todo el proyecto) para actualizar `plots/`, `.latex/`, `resumen_optimizacion.md`, `DatosV2/Frecuencia/resumen_frecuencia.md` y [DatosV2/resumen_raw_full.md](DatosV2/resumen_raw_full.md).
