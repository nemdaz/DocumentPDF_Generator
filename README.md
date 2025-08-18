# DocumentPDF Generator

Generador de documentos **PDF ficticios y configurables** en **Python** para **QA/Testing**.  
Permite definir tipo de documento, correlativo, cantidad de anexos y rangos de peso (XS, S, M, L, XL).

## 🚀 Uso

```bash
python 01_GenDoc.py --tipo T --correlativo 9501 --anexos 3 --peso-doc XS --peso-anx S
```

### Parámetros configurables

| Parámetro       | Valores posibles                                                                 | Descripción                                 |
|-----------------|-----------------------------------------------------------------------------------|---------------------------------------------|
| `--tipo`        | `T` = RESOL · `D` = SERVICIO                                                 | Tipo de documento                           |
| `--correlativo` | Número entero (se completa a 8 dígitos)                                           | Identificador del documento                  |
| `--anexos`      | Número entero                                                                      | Rango de cantidad de anexos a generar                 |
| `--peso-doc`    | `XS` <1 MB · `S` 1–5 MB · `M` 5–10 MB · `L` 10–50 MB · `XL` 50–100 MB            | Rango de peso objetivo del documento principal        |
| `--peso-anx`    | Mismo criterio que `--peso-doc`                                                   | Rango de peso objetivo de los anexos                  |

## 📂 Salida

Se crea una carpeta por documento dentro de `01_Output/`:

```
01_Output/
 ├─ 00009501-2025-RESOL/
 │   ├─ 00009501-2025-RESOL.pdf              # Documento principal
 │   └─ Anexo 001 - 00009501-2025-RESOL.pdf  # Anexos (si aplica)
 ├─ output_00009501-2025-RESOL.json          # Detalle del set generado
 └─ output_items.json                        # Registro acumulado de ejecuciones
```

## 🛠️ Requisitos

- Python 3.8+
- Dependencias:

```bash
pip install reportlab pillow
```

## 📌 Casos de uso

- Generar **expedientes simulados** con anexos.  
- Pruebas de **almacenamiento y performance**.  
- Validar límites de **peso de archivo** en sistemas documentales.
