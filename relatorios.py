# relatorios.py
"""
Geração do PDF com gráficos e estatísticas (ReportLab) e exportações XLSX/CSV.
"""

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.lib import colors
import pandas as pd
from io import BytesIO
import os
from typing import List, Optional, Dict

def _titulo(c: canvas.Canvas, titulo: str, subtitulo: Optional[str] = None):
    c.setFont("Helvetica-Bold", 16)
    c.setFillColorRGB(0/255, 79/255, 108/255)  # azul escuro
    c.drawString(2*cm, 27.5*cm, titulo)
    if subtitulo:
        c.setFont("Helvetica", 10)
        c.setFillColorRGB(31/255, 119/255, 180/255)
        c.drawString(2*cm, 26.9*cm, subtitulo)
    c.setFillColor(colors.black)

def _texto(c: canvas.Canvas, x, y, txt, size=10, bold=False):
    c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
    c.drawString(x, y, txt)

def _img(c: canvas.Canvas, png_bytes: bytes, x: float, y: float, w: float):
    img = ImageReader(BytesIO(png_bytes))
    iw, ih = img.getSize()
    ratio = w / iw
    h = ih * ratio
    c.drawImage(img, x, y, width=w, height=h, preserveAspectRatio=True, mask='auto')
    return h

def salvar_pdf_relatorio(
    caminho_pdf: str,
    cabecalho: Dict[str, str],
    graficos: List[bytes],
    resumo: Dict[str, float],
    dist_severidade: Optional[pd.DataFrame] = None
):
    """
    Cria um PDF em A4 com gráficos e um bloco de estatísticas.
    """
    c = canvas.Canvas(caminho_pdf, pagesize=A4)
    largura, _ = A4

    # Cabeçalho
    _titulo(c, "Relatório de Alarmes", cabecalho.get("subtitulo", ""))

    # Resumo
    y = 25.5*cm
    _texto(c, 2*cm, y, f"Usina: {cabecalho.get('usina','')}", 11, True); y -= 0.6*cm
    _texto(c, 2*cm, y, f"Período: {cabecalho.get('periodo','')}", 11); y -= 0.6*cm
    _texto(c, 2*cm, y, f"Alarmes processados: {resumo.get('qtd_alarmes',0)}", 11); y -= 0.6*cm
    _texto(c, 2*cm, y, f"Tempo total ativo: {resumo.get('tempo_total_h',0):.2f} h", 11); y -= 0.6*cm
    _texto(c, 2*cm, y, f"Tempo médio diário: {resumo.get('media_diaria_h',0):.2f} h", 11); y -= 1.0*cm

    # Gráficos
    x = 2*cm
    w = largura - 4*cm
    y_g = 18.5*cm
    for g in graficos:
        if not g:
            continue
        h = _img(c, g, x, y_g, w)
        y_g -= (h + 0.8*cm)
        if y_g < 4*cm:
            c.showPage()
            _titulo(c, "Relatório de Alarmes (continuação)", cabecalho.get("subtitulo", ""))
            y_g = 25*cm

    # Tabela simples de severidade
    if dist_severidade is not None and not dist_severidade.empty:
        c.showPage()
        _titulo(c, "Distribuição por Severidade", cabecalho.get("subtitulo", ""))
        y = 25*cm
        _texto(c, 2*cm, y, "Severidade | Horas", 11, True); y -= 0.6*cm
        for _, row in dist_severidade.iterrows():
            _texto(c, 2*cm, y, f"{row['severity_name']}: {row['duracao_horas']:.2f} h", 10)
            y -= 0.5*cm

    c.save()

def salvar_xlsx_csv(
    base_name: str,
    df_bruto: pd.DataFrame,
    resumo_por_usina: Optional[Dict[str, Dict]] = None
) -> Dict[str, str]:
    """
    Salva os dados brutos em CSV e XLSX.
    - CSV: único com todas as linhas.
    - XLSX: uma aba "Dados" ou várias abas por usina se resumo_por_usina fornecido.
    """
    colunas = [
        "id", "usina_id", "usina_nome",
        "date_time", "clear_date", "duracao_horas",
        "severity_name", "equipment_id", "tele_object_id", "description"
    ]
    df_out = df_bruto.copy()
    for c in colunas:
        if c not in df_out.columns:
            df_out[c] = None
    df_out = df_out[colunas]

    caminho_csv = os.path.join("outputs", f"{base_name}.csv")
    df_out.to_csv(caminho_csv, index=False, sep=";")

    caminho_xlsx = os.path.join("outputs", f"{base_name}.xlsx")
    with pd.ExcelWriter(caminho_xlsx, engine="openpyxl") as writer:
        if resumo_por_usina:
            for usina_nome, _ in resumo_por_usina.items():
                aba_nome = (usina_nome[:28] if len(usina_nome) > 28 else usina_nome) or "Usina"
                df_out[df_out["usina_nome"] == usina_nome].to_excel(writer, sheet_name=aba_nome, index=False)
        else:
            df_out.to_excel(writer, sheet_name="Dados", index=False)

    return {"csv": caminho_csv, "xlsx": caminho_xlsx}