import argparse
import io
import json
import random
import shutil
from datetime import datetime
from math import ceil, floor
from pathlib import Path

from PIL import Image, ImageDraw
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas
from reportlab.pdfgen.canvas import Canvas

# --- CONFIGURACIÓN ---
DIRECTORIO_SALIDA = Path(__file__).parent / "01_Output"
TEXTO_BASE_DOCUMENTO = (
    "La presente resolución tiene como finalidad establecer los lineamientos generales "
    "para la ejecución de los procesos administrativos conforme a la normativa vigente..."
)
TEXTO_BASE_ANEXO = (
    "El presente anexo complementa la resolución adjunta con datos adicionales, "
    "gráficos, tablas y especificaciones técnicas que son necesarias para su correcta..."
)
MARGENES = (20 * mm, 20 * mm)
TIPO_DOCUMENTOS = {"T": "{correlativo}-{año}-RESOL", "D": "{correlativo}-{año}-SERVICE"}
PESOS_MB = {"XS": (0.1, 0.3), "S": (0.1, 1), "M": (1, 5), "L": (5, 10), "XL": (10, 50)}

# --- VARIABLES GLOBALES Y FUNCIONES DE AYUDA ---
LINEAS_DOCUMENTO_PRECALCULADAS, LINEAS_ANEXO_PRECALCULADAS = None, None
IMAGENES_UNICAS_PRECARGADAS, IMAGEN_BASE_ORIGINAL = [], None
NUM_IMAGENES_A_PRECARGAR_INICIAL = 50

def _leer_json_array(ruta_archivo: Path) -> list:
    if not ruta_archivo.exists(): return []
    try:
        with open(ruta_archivo, "r", encoding="utf-8") as f: data = json.load(f)
        return data if isinstance(data, list) else []
    except (json.JSONDecodeError, FileNotFoundError): return []

def _escribir_json_array(ruta_archivo: Path, data: list):
    with open(ruta_archivo, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def backup_set_existente(directorio_base: Path, nombre_set: str) -> str:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    nuevo_nombre_set = f"{nombre_set}_OLD_{timestamp}"
    
    output_items = _leer_json_array(directorio_base / "output_items.json")
    items_filtrados, item_a_mover = [], None
    for item in output_items:
        if item.get("idSet") == nombre_set: item_a_mover = item
        else: items_filtrados.append(item)
            
    if item_a_mover:
        _escribir_json_array(directorio_base / "output_items.json", items_filtrados)
        item_a_mover["idSet"] = nuevo_nombre_set
        backup_items = _leer_json_array(directorio_base / "backup_items.json")
        backup_items.append(item_a_mover)
        _escribir_json_array(directorio_base / "backup_items.json", backup_items)

    shutil.move(str(directorio_base / nombre_set), str(directorio_base / nuevo_nombre_set))
    return nuevo_nombre_set

def crear_carpeta_documento(base_path: Path, nombre_documento: str):
    carpeta = base_path / nombre_documento
    carpeta.mkdir(parents=True, exist_ok=True)
    return carpeta

def generar_imagen_base_compleja():
    ancho, alto = 480, 360; img = Image.new("RGB", (ancho, alto),color=(255, 255, 255)); draw = ImageDraw.Draw(img)
    for _ in range(100): x0,y0,x1,y1=random.randint(0,ancho-10),random.randint(0,alto-10),random.randint(10,150),random.randint(10,150); c=(random.randint(0,255),random.randint(0,255),random.randint(0,255)); draw.rectangle([x0,y0,x0+x1,y0+y1],fill=c)
    for _ in range(40): x0,y0,x1,y1=random.randint(0,ancho),random.randint(0,alto),random.randint(0,ancho),random.randint(0,alto); c=(random.randint(0,255),random.randint(0,255),random.randint(0,255)); draw.line([x0,y0,x1,y1],fill=c,width=random.randint(1,3))
    return img

def generar_imagen_unica_con_circulo(base_img):
    img=base_img.copy(); draw=ImageDraw.Draw(img); ancho,alto=img.size; r=random.randint(5,20); cx,cy=random.randint(r,ancho-r),random.randint(r,alto-r); x0,y0,x1,y1=cx-r,cy-r,cx+r,cy+r; c=(random.randint(0,255),random.randint(0,255),random.randint(0,255),128); draw.ellipse([x0,y0,x1,y1],fill=c); buf=io.BytesIO(); img.save(buf,format="PNG"); buf.seek(0)
    return ImageReader(buf)

def añadir_mas_imagenes_unicas(cantidad):
    for _ in range(cantidad): IMAGENES_UNICAS_PRECARGADAS.append(generar_imagen_unica_con_circulo(IMAGEN_BASE_ORIGINAL))

def ajustar_texto_a_lineas_una_vez(texto, font, size, max_w, c_obj: Canvas):
    c_obj.setFont(font,size); pal=texto.split(" "); lin,act=[],[]
    for p in pal:
        pru=" ".join(act+[p])
        if c_obj.stringWidth(pru,font,size)<max_w: act.append(p)
        else: lin.append(" ".join(act)); act=[p]
    lin.append(" ".join(act)); return lin

def agregar_contenido_pagina(c: Canvas, lineas, titulo, img):
    mx,my=MARGENES; _,alto=A4; c.setFont("Helvetica-Bold",12); c.drawString(mx,alto-my-(5*mm),titulo); c.setFont("Helvetica",10); y=alto-my-(20*mm)
    for l in lineas: c.drawString(mx,y,l); y-=11
    c.drawImage(img,mx,my+100,width=480,height=360)

def estimar_peso_pagina(tipo):
    buf=io.BytesIO(); c=canvas.Canvas(buf,pagesize=A4); lin=LINEAS_DOCUMENTO_PRECALCULADAS if tipo=="documento" else LINEAS_ANEXO_PRECALCULADAS; img=IMAGENES_UNICAS_PRECARGADAS[0] if IMAGENES_UNICAS_PRECARGADAS else generar_imagen_unica_con_circulo(generar_imagen_base_compleja()); agregar_contenido_pagina(c,lin,"Est",img); c.showPage(); c.save()
    return buf.tell()/1024

def generar_pdf_final(path, lineas, min_mb, max_mb, peso_pag):
    if peso_pag==0: return {"status":"failed","message":"Peso estimado por página es 0."}
    min_k,max_k=min_mb*1024,max_mb*1024; min_p,max_p=ceil(min_k/peso_pag),floor(max_k/peso_pag)
    if min_p>max_p: min_p=max_p=max(1,min_p)
    for _ in range(5):
        num_p=random.randint(min_p,max_p)
        if num_p>len(IMAGENES_UNICAS_PRECARGADAS): añadir_mas_imagenes_unicas(num_p-len(IMAGENES_UNICAS_PRECARGADAS))
        imgs=random.sample(IMAGENES_UNICAS_PRECARGADAS,num_p); buf=io.BytesIO(); c=canvas.Canvas(buf,pagesize=A4)
        for i in range(num_p): agregar_contenido_pagina(c,lineas,path.name,imgs[i]); c.showPage()
        c.save(); peso_k=buf.tell()/1024
        if min_k<=peso_k<=max_k:
            with open(path,"wb") as f: f.write(buf.getvalue())
            return {"status":"ok","message":"Archivo generado.","pesoRealKb":round(peso_k),"paginas":num_p}
    return {"status":"failed","message":"No se pudo generar en el rango de peso."}

def actualizar_informes(output_data: dict):
    """
    Guarda el informe individual en la raíz de salida y actualiza el acumulativo.
    """
    id_set = output_data["idSet"]
    
    # Guardar informe individual en la raíz, con nombre dinámico
    item_path = DIRECTORIO_SALIDA / f"output_{id_set}.json"
    with open(item_path, "w", encoding="utf-8") as f:
        json.dump(output_data, f, indent=2, ensure_ascii=False)
    
    # Actualizar informe acumulativo (array JSON)
    items = _leer_json_array(DIRECTORIO_SALIDA / "output_items.json")
    items.append(output_data)
    _escribir_json_array(DIRECTORIO_SALIDA / "output_items.json", items)
    
    print(json.dumps(output_data, indent=2, ensure_ascii=False))

def generar_set_unico(args):
    global LINEAS_DOCUMENTO_PRECALCULADAS,LINEAS_ANEXO_PRECALCULADAS,IMAGENES_UNICAS_PRECARGADAS,IMAGEN_BASE_ORIGINAL

    c_temp=canvas.Canvas(io.BytesIO(),pagesize=A4); ancho_disp=A4[0]-(2*MARGENES[0])
    LINEAS_DOCUMENTO_PRECALCULADAS=ajustar_texto_a_lineas_una_vez(TEXTO_BASE_DOCUMENTO*3,"Helvetica",10,ancho_disp,c_temp)
    LINEAS_ANEXO_PRECALCULADAS=ajustar_texto_a_lineas_una_vez(TEXTO_BASE_ANEXO*3,"Helvetica",10,ancho_disp,c_temp)
    IMAGEN_BASE_ORIGINAL=generar_imagen_base_compleja(); añadir_mas_imagenes_unicas(NUM_IMAGENES_A_PRECARGAR_INICIAL)

    peso_doc,peso_anx=estimar_peso_pagina("documento"),estimar_peso_pagina("anexo")
    correlativo=f"{args.correlativo:08d}"
    nombre_res=TIPO_DOCUMENTOS[args.tipo].format(correlativo=correlativo,año=datetime.now().year)
    
    DIRECTORIO_SALIDA.mkdir(exist_ok=True)
    nombre_backup = None
    if (DIRECTORIO_SALIDA/nombre_res).exists():
        nombre_backup = backup_set_existente(DIRECTORIO_SALIDA, nombre_res)

    carpeta_set=crear_carpeta_documento(DIRECTORIO_SALIDA,nombre_res)
    num_anexos_gen=random.randint(0,args.anexos)
    
    output={"idSet":nombre_res, "correlativo":correlativo}
    if nombre_backup:
        output["backup"] = nombre_backup
    
    output.update({
        "parametrosEjecucion":{"tipo":args.tipo,"anexosMax":args.anexos,"anexosGen":num_anexos_gen,"pesoR":args.peso_doc,"pesoA":args.peso_anx},
        "documentos":[]
    })

    min_r,max_r=PESOS_MB[args.peso_doc]; ruta_r=carpeta_set/f"{nombre_res}.pdf"
    res_r=generar_pdf_final(ruta_r,LINEAS_DOCUMENTO_PRECALCULADAS,min_r,max_r,peso_doc)
    output["documentos"].append({"tipo":"Resolucion","nombre":ruta_r.name,"rango":args.peso_doc,**res_r})

    min_a,max_a=PESOS_MB[args.peso_anx]
    for i in range(1,num_anexos_gen+1):
        nombre_a=f"Anexo {i:03d} - {nombre_res}.pdf"; ruta_a=carpeta_set/nombre_a
        res_a=generar_pdf_final(ruta_a,LINEAS_ANEXO_PRECALCULADAS,min_a,max_a,peso_anx)
        output["documentos"].append({"tipo":"Anexo","num":i,"nombre":nombre_a,"rango":args.peso_anx,**res_a})

    actualizar_informes(output)

if __name__=="__main__":
    parser=argparse.ArgumentParser(
        description="Generador de Sets de Documentos PDF.",
        formatter_class=argparse.RawTextHelpFormatter,
        epilog="Uso: python %(prog)s --tipo T --correlativo 9501 --anexos 5 --peso-doc XS --peso-anx M"
    )
    parser.add_argument("--tipo",required=True,choices=TIPO_DOCUMENTOS.keys(),help="Tipo de documento.")
    parser.add_argument("--correlativo",required=True,type=int,help="Número correlativo base.")
    parser.add_argument("--anexos",required=True,type=int,help="Número MÁXIMO de anexos a generar (0-N).")
    parser.add_argument("--peso-doc",required=True,choices=PESOS_MB.keys(),help="Rango de peso para el documento.")
    parser.add_argument("--peso-anx",required=True,choices=PESOS_MB.keys(),help="Rango de peso para cada anexo.")
    args=parser.parse_args()
    generar_set_unico(args)
    
    # Ejm:
    # python 01_GenDoc.py --tipo T --correlativo 777 --anexos 4 --peso-doc XS --peso-anx XS