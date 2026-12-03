from __future__ import annotations

import io
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen import canvas

from app.core.config import settings
from app.models.documento import Documento
from app.models.empresa import Empresa

ACCENT = colors.HexColor("#1F5BA8")
HEADER_BG = colors.HexColor("#DCE4F0")
BORDER = colors.HexColor("#B8C4D4")
TEXT = colors.HexColor("#1F2933")
TEXT_MUTED = colors.HexColor("#44546A")
RED_WARN = colors.HexColor("#B91C1C")

PAGE_W, PAGE_H = A4
MARGIN = 15 * mm


_UNIDADES = ["", "um", "dois", "tres", "quatro", "cinco", "seis", "sete", "oito", "nove",
             "dez", "onze", "doze", "treze", "catorze", "quinze", "dezasseis",
             "dezassete", "dezoito", "dezanove"]
_DEZENAS = ["", "", "vinte", "trinta", "quarenta", "cinquenta", "sessenta",
            "setenta", "oitenta", "noventa"]
_CENTENAS = ["", "cento", "duzentos", "trezentos", "quatrocentos", "quinhentos",
             "seiscentos", "setecentos", "oitocentos", "novecentos"]


def _grupo(n: int) -> str:
    if n == 0:
        return "zero"
    if n == 100:
        return "cem"
    partes = []
    if n >= 100:
        partes.append(_CENTENAS[n // 100])
        n %= 100
    if n >= 20:
        d = _DEZENAS[n // 10]
        u = n % 10
        partes.append(d + (" e " + _UNIDADES[u] if u else ""))
    elif n > 0:
        partes.append(_UNIDADES[n])
    return " e ".join(partes)


def valor_por_extenso(v: Decimal) -> str:
    inteiro = int(v)
    cent = int(round((v - inteiro) * 100))
    partes = []
    if inteiro == 0:
        partes.append("zero")
    else:
        milhoes = inteiro // 1_000_000
        milhares = (inteiro % 1_000_000) // 1_000
        resto = inteiro % 1_000
        if milhoes:
            partes.append(_grupo(milhoes) + (" milhao" if milhoes == 1 else " milhoes"))
        if milhares:
            partes.append(_grupo(milhares) + " mil")
        if resto:
            partes.append(_grupo(resto))
    texto = " e ".join(partes) + (" meticais" if inteiro != 1 else " metical")
    if cent:
        texto += f" e {_grupo(cent)} centavos"
    return texto[0].upper() + texto[1:]


def _fmt(v: Decimal) -> str:
    try:
        n = float(v)
    except Exception:
        return str(v)
    return f"{n:,.2f}".replace(",", " ").replace(".", ",")


def _draw_linha(c, x1, y, x2, color=BORDER, w=0.5):
    c.setStrokeColor(color)
    c.setLineWidth(w)
    c.line(x1, y, x2, y)


def _draw_caixa(c, x, y, w, h, fill=None, stroke=BORDER):
    if fill:
        c.setFillColor(fill)
        c.rect(x, y, w, h, fill=1, stroke=0)
    if stroke:
        c.setStrokeColor(stroke)
        c.setLineWidth(0.5)
        c.rect(x, y, w, h, fill=0, stroke=1)


def _draw_logo(c, empresa: Empresa | None, x, y, w, h) -> bool:
    from app.core.paths import LOGOS_DIR
    if empresa and empresa.logotipo_path:
        caminho = LOGOS_DIR / empresa.logotipo_path
        if caminho.exists():
            try:
                c.drawImage(
                    str(caminho), x, y, width=w, height=h,
                    preserveAspectRatio=True, anchor="c",
                )
                return True
            except Exception:
                pass
    return False


# =====================================================================
# Dados bancários (multi-conta com fallback para o legado)
# =====================================================================
def _draw_dados_bancarios(c, empresa: Empresa | None, x, y, max_w) -> float:
    """Desenha as contas bancárias empilhadas. Devolve o Y após a caixa."""
    if not empresa:
        return y
    contas = [
        cb for cb in (getattr(empresa, "contas_bancarias", None) or [])
        if getattr(cb, "ativo", True)
    ]
    if not contas and (empresa.banco or empresa.nib or empresa.conta):
        return _draw_dados_bancarios_legacy(c, empresa, x, y, max_w)
    if not contas:
        return y

    altura_por_conta = 14 * mm
    box_h = 8 * mm + altura_por_conta * len(contas) + 2 * mm

    _draw_caixa(c, x, y - box_h, max_w, box_h, fill=colors.white)
    c.setFillColor(HEADER_BG)
    c.rect(x, y - 5 * mm, max_w, 5 * mm, fill=1, stroke=0)
    c.setFillColor(TEXT_MUTED)
    c.setFont("Helvetica-Bold", 8)
    c.drawString(x + 3 * mm, y - 4 * mm, "DADOS BANCÁRIOS")

    ly = y - 10 * mm
    for conta in contas:
        marca = " ★" if getattr(conta, "principal", False) else ""
        c.setFillColor(TEXT)
        c.setFont("Helvetica-Bold", 8.5)
        c.drawString(x + 3 * mm, ly, f"{conta.banco}{marca}")

        c.setFont("Helvetica", 8)
        c.setFillColor(TEXT_MUTED)
        c.drawString(x + 3 * mm, ly - 3.5 * mm, f"Titular: {conta.titular}")

        linha_extra = f"Conta: {conta.conta}"
        if conta.nib:
            linha_extra += f"   NIB: {conta.nib}"
        if conta.swift:
            linha_extra += f"   SWIFT: {conta.swift}"
        c.drawString(x + 3 * mm, ly - 7 * mm, linha_extra)

        ly -= altura_por_conta

    return y - box_h - 2 * mm


def _draw_dados_bancarios_legacy(c, empresa: Empresa, x, y, max_w) -> float:
    box_h = 14 * mm
    _draw_caixa(c, x, y - box_h, max_w, box_h, fill=colors.white)
    c.setFillColor(HEADER_BG)
    c.rect(x, y - 5 * mm, max_w, 5 * mm, fill=1, stroke=0)
    c.setFillColor(TEXT_MUTED)
    c.setFont("Helvetica-Bold", 8)
    c.drawString(x + 3 * mm, y - 4 * mm, "DADOS BANCÁRIOS")
    c.setFillColor(TEXT)
    c.setFont("Helvetica", 8)
    c.drawString(x + 3 * mm, y - 9 * mm, f"{empresa.banco or ''}")
    c.drawString(x + 3 * mm, y - 12 * mm, f"NIB: {empresa.nib or ''}   Conta: {empresa.conta or ''}")
    return y - box_h - 2 * mm


# =====================================================================
# Cabeçalho
# =====================================================================
def _desenhar_cabecalho(c, doc: Documento, empresa: Empresa | None, via: str, y):
    logo_w, logo_h = 30 * mm, 20 * mm
    tem_logo = _draw_logo(c, empresa, MARGIN, y - logo_h, logo_w, logo_h)
    x_info = MARGIN + logo_w + 6 * mm if tem_logo else MARGIN

    c.setFillColor(ACCENT)
    c.setFont("Helvetica-Bold", 12)
    c.drawString(x_info, y - 5 * mm, empresa.designacao if empresa else "[Nome da empresa], Lda")

    c.setFillColor(TEXT_MUTED)
    c.setFont("Helvetica", 8)
    linha_y = y - 10 * mm
    c.drawString(x_info, linha_y, empresa.morada if empresa else "[Morada]")
    linha_y -= 4 * mm
    nuit = empresa.nuit if empresa else "[NUIT]"
    tel = empresa.telefone if empresa else ""
    c.drawString(x_info, linha_y, f"NUIT {nuit}" + (f" · Tel. {tel}" if tel else ""))
    linha_y -= 4 * mm
    extra = []
    if empresa and empresa.email:
        extra.append(empresa.email)
    c.drawString(x_info, linha_y, " · ".join(extra) if extra else "")

    titulo_x = PAGE_W - MARGIN
    c.setFillColor(ACCENT)

    titulos = {
        "FT": "FATURA",
        "VD": "VENDA A DINHEIRO",
        "FS": "FATURA SIMPLIFICADA",
        "NC": "NOTA DE CRÉDITO",
        "ND": "NOTA DE DÉBITO",
        "RC": "RECIBO",
        "COT": "COTAÇÃO",
        "PRO": "PROFORMA",
        "GR": "GUIA DE REMESSA",
        "PO": "P.O. / ORDEM DE COMPRA",
        "OS": "ORDEM DE SERVIÇO",
        "RQ": "REQUISIÇÃO",
    }
    tipo_str = doc.tipo_documento.value if hasattr(doc.tipo_documento, "value") else str(doc.tipo_documento)
    titulo_doc = titulos.get(tipo_str.upper(), "DOCUMENTO")

    if len(titulo_doc) > 12:
        c.setFont("Helvetica-Bold", 14)
    elif len(titulo_doc) > 8:
        c.setFont("Helvetica-Bold", 18)
    else:
        c.setFont("Helvetica-Bold", 24)

    c.drawRightString(titulo_x, y - 8 * mm, titulo_doc)

    c.setFillColor(TEXT)
    c.setFont("Helvetica-Bold", 11)
    c.drawRightString(titulo_x, y - 14 * mm, doc.numero_formatado or "RASCUNHO")

    badge_w, badge_h = 30 * mm, 6 * mm
    badge_x = titulo_x - badge_w
    badge_y = y - 22 * mm
    _draw_caixa(c, badge_x, badge_y, badge_w, badge_h,
                fill=ACCENT if doc.fiscal else RED_WARN,
                stroke=ACCENT if doc.fiscal else RED_WARN)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 9)
    c.drawCentredString(badge_x + badge_w / 2, badge_y + 1.8 * mm, via)

    if not doc.fiscal:
        c.setFillColor(RED_WARN)
        c.setFont("Helvetica-Bold", 10)
        c.drawRightString(titulo_x, y - 26 * mm, "*** Este documento não serve de fatura ***")

    y = y - 32 * mm
    _draw_linha(c, MARGIN, y, PAGE_W - MARGIN, color=BORDER)
    return y


def _info_documento(doc: Documento, origem_doc: Documento | None) -> list[tuple[str, str]]:
    tipo = doc.tipo_documento.value if hasattr(doc.tipo_documento, "value") else str(doc.tipo_documento)
    data_str = doc.data_documento.strftime("%d/%m/%Y") if doc.data_documento else ""
    venc_str = doc.data_vencimento.strftime("%d/%m/%Y") if doc.data_vencimento else ""

    if tipo in ("FT", "VD", "FS"):
        info = [("Data", data_str)]
        if venc_str:
            info.append(("Vencimento", venc_str))
        if doc.condicao_pagamento:
            info.append(("Condição de pagamento", doc.condicao_pagamento))
        info.append(("Moeda", "MZN"))
        if doc.ordem_servico:
            info.append(("O.S.", doc.ordem_servico))
        if doc.ordem_compra:
            info.append(("P.O. / O.C.", doc.ordem_compra))
        if doc.requisicao:
            info.append(("Requisição", doc.requisicao))
        if doc.doc_origem_ref:
            info.append(("Doc. Origem", doc.doc_origem_ref))
        return info

    if tipo == "NC":
        info = [("Data", data_str)]
        if origem_doc:
            info.append(("Fatura de referência", origem_doc.numero_formatado))
            if origem_doc.data_documento:
                info.append(("Emitida em", origem_doc.data_documento.strftime("%d/%m/%Y")))
        return info

    if tipo == "ND":
        info = [("Data", data_str)]
        if origem_doc:
            info.append(("Fatura de referência", origem_doc.numero_formatado))
            if origem_doc.data_documento:
                info.append(("Emitida em", origem_doc.data_documento.strftime("%d/%m/%Y")))
        info.append(("Moeda", "MZN"))
        return info

    if tipo in ("PO", "OS", "RQ"):
        info = [("Data", data_str)]
        if venc_str:
            info.append(("Vencimento", venc_str))
        if doc.condicao_pagamento:
            info.append(("Condição de pagamento", doc.condicao_pagamento))
        info.append(("Moeda", "MZN"))
        info.append(("Nº Documento", doc.numero_formatado))
        return info

    if tipo in ("COT", "PRO", "GR"):
        info = [("Data", data_str)]
        if venc_str:
            info.append(("Vencimento", venc_str))
        if doc.condicao_pagamento:
            info.append(("Condição de pagamento", doc.condicao_pagamento))
        info.append(("Moeda", "MZN"))
        return info

    return [("Data", data_str), ("Moeda", "MZN")]


def _altura_caixa(n_cli: int, n_doc: int) -> float:
    h_cli = 4 + 4 + 4.5 + (n_cli - 1) * 4 + 2
    h_doc = 4 + 4 + n_doc * 4 + 2
    return max(h_cli, h_doc) * mm


def _desenhar_pagina(
    c, doc: Documento, empresa: Empresa | None, via: str,
    origem_doc: Documento | None = None,
) -> None:
    y = PAGE_H - MARGIN
    y = _desenhar_cabecalho(c, doc, empresa, via, y)

    info_doc = _info_documento(doc, origem_doc)

    cli_extras = []
    if doc.cliente_numero:
        cli_extras.append(f"N.º Cliente: {doc.cliente_numero}")
    if doc.cliente_contacto:
        cli_extras.append(f"Contacto: {doc.cliente_contacto}")

    n_cli = 3 + len(cli_extras)
    n_doc = max(len(info_doc), 1)
    box_h = _altura_caixa(n_cli, n_doc)

    box_y = y - box_h
    box_w = (PAGE_W - 2 * MARGIN - 6 * mm) / 2
    box_cli_x = MARGIN
    box_doc_x = MARGIN + box_w + 6 * mm

    header_y = box_y + box_h - 4 * mm

    # --- Caixa Cliente ---
    _draw_caixa(c, box_cli_x, box_y, box_w, box_h, fill=colors.white)
    c.setFillColor(HEADER_BG)
    c.rect(box_cli_x, header_y, box_w, 4 * mm, fill=1, stroke=0)
    c.setFillColor(TEXT_MUTED)
    c.setFont("Helvetica-Bold", 8)
    c.drawString(box_cli_x + 3 * mm, header_y + 1.3 * mm, "CLIENTE")

    info_y = header_y - 4.5 * mm
    c.setFillColor(TEXT)
    c.setFont("Helvetica-Bold", 10)
    c.drawString(box_cli_x + 3 * mm, info_y, doc.cliente_nome or "")
    info_y -= 4 * mm
    c.setFont("Helvetica", 8.5)
    c.drawString(box_cli_x + 3 * mm, info_y, doc.cliente_morada or "")
    info_y -= 4 * mm
    c.drawString(box_cli_x + 3 * mm, info_y, f"NUIT {doc.cliente_nuit}")
    info_y -= 4 * mm
    c.setFont("Helvetica", 8)
    for extra in cli_extras:
        c.drawString(box_cli_x + 3 * mm, info_y, extra)
        info_y -= 4 * mm

    # --- Caixa Documento ---
    _draw_caixa(c, box_doc_x, box_y, box_w, box_h, fill=colors.white)
    c.setFillColor(HEADER_BG)
    c.rect(box_doc_x, header_y, box_w, 4 * mm, fill=1, stroke=0)
    c.setFillColor(TEXT_MUTED)
    c.setFont("Helvetica-Bold", 8)
    c.drawString(box_doc_x + 3 * mm, header_y + 1.3 * mm, "DOCUMENTO")

    info_y = header_y - 4 * mm
    c.setFont("Helvetica", 8)
    for label, valor in info_doc:
        c.setFillColor(TEXT_MUTED)
        c.drawString(box_doc_x + 3 * mm, info_y, label)
        if valor:
            c.setFillColor(TEXT)
            c.drawRightString(box_doc_x + box_w - 3 * mm, info_y, str(valor))
        info_y -= 4 * mm

    # Tabela de linhas
    y = box_y - 3 * mm
    col_widths = [20 * mm, 70 * mm, 12 * mm, 26 * mm, 12 * mm, 12 * mm, None]
    total_fixed = sum(w for w in col_widths if w)
    col_widths[-1] = PAGE_W - 2 * MARGIN - total_fixed
    headers = ["Artigo", "Descrição", "Qtd.", "Preço unit.", "Desc.%", "IVA%", "Valor"]

    th = 7 * mm
    c.setFillColor(ACCENT)
    c.rect(MARGIN, y - th, PAGE_W - 2 * MARGIN, th, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 8)
    x = MARGIN
    for w, h in zip(col_widths, headers):
        if h in ("Qtd.", "Preço unit.", "Desc.%", "IVA%", "Valor"):
            c.drawRightString(x + w - 2 * mm, y - th + 2.2 * mm, h)
        else:
            c.drawString(x + 2 * mm, y - th + 2.2 * mm, h)
        x += w
    y -= th

    c.setFillColor(TEXT)
    c.setFont("Helvetica", 8)
    for idx, linha in enumerate(doc.linhas):
        descricao = linha.descricao or ""
        col_desc_w = col_widths[1] - 4 * mm
        desc_lines = simpleSplit(descricao, "Helvetica", 8, col_desc_w)
        rh = max(7 * mm, (len(desc_lines) * 3.5 * mm) + 3 * mm)

        if idx % 2 == 1:
            c.setFillColor(colors.HexColor("#F6F8FB"))
            c.rect(MARGIN, y - rh, PAGE_W - 2 * MARGIN, rh, fill=1, stroke=0)

        c.setFillColor(TEXT)
        c.setFont("Helvetica", 8)
        x = MARGIN
        text_y = y - 4 * mm

        c.drawString(x + 2 * mm, text_y, linha.codigo)
        x += col_widths[0]

        for line in desc_lines:
            c.drawString(x + 2 * mm, text_y, line)
            text_y -= 3.5 * mm

        x += col_widths[1]
        text_y = y - 4 * mm

        c.drawRightString(x + col_widths[2] - 2 * mm, text_y, str(int(linha.quantidade)))
        x += col_widths[2]
        c.drawRightString(x + col_widths[3] - 2 * mm, text_y, _fmt(linha.preco_unitario))
        x += col_widths[3]
        c.drawRightString(x + col_widths[4] - 2 * mm, text_y, f"{linha.desconto_percentual:g}")
        x += col_widths[4]
        c.drawRightString(x + col_widths[5] - 2 * mm, text_y, f"{linha.taxa_iva:g}")
        x += col_widths[5]
        c.drawRightString(x + col_widths[6] - 2 * mm, text_y, _fmt(linha.total_linha))

        y -= rh
        _draw_linha(c, MARGIN, y, PAGE_W - MARGIN, color=BORDER, w=0.3)

    y -= 8 * mm

    # Resumo IVA
    iva_box_w = 90 * mm
    iva_box_h = 18 * mm
    _draw_caixa(c, MARGIN, y - iva_box_h, iva_box_w, iva_box_h, fill=colors.white)
    c.setFillColor(HEADER_BG)
    c.rect(MARGIN, y - 6 * mm, iva_box_w, 5 * mm, fill=1, stroke=0)
    c.setFillColor(TEXT_MUTED)
    c.setFont("Helvetica-Bold", 8)
    c.drawString(MARGIN + 3 * mm, y - 5 * mm, "Resumo de IVA")
    c.drawRightString(MARGIN + 48 * mm, y - 5 * mm, "Incidência")
    c.drawRightString(MARGIN + 65 * mm, y - 5 * mm, "Taxa")
    c.drawRightString(MARGIN + iva_box_w - 3 * mm, y - 5 * mm, "Valor IVA")

    por_taxa: dict[Decimal, dict] = {}
    for l in doc.linhas:
        t = l.taxa_iva
        if t not in por_taxa:
            por_taxa[t] = {"base": Decimal("0"), "iva": Decimal("0")}
        por_taxa[t]["base"] += l.base_tributavel
        por_taxa[t]["iva"] += l.valor_iva

    c.setFillColor(TEXT)
    c.setFont("Helvetica", 8.5)
    ly = y - 10 * mm
    for taxa, vals in sorted(por_taxa.items(), reverse=True):
        c.drawString(MARGIN + 3 * mm, ly, f"IVA {taxa:g}%")
        c.drawRightString(MARGIN + 48 * mm, ly, _fmt(vals["base"]))
        c.drawRightString(MARGIN + 65 * mm, ly, f"{taxa:g}%")
        c.drawRightString(MARGIN + iva_box_w - 3 * mm, ly, _fmt(vals["iva"]))
        ly -= 5 * mm

    # Totais
    tot_w = 90 * mm
    tot_x = PAGE_W - MARGIN - tot_w
    tot_h = 26 * mm
    _draw_caixa(c, tot_x, y - tot_h, tot_w, tot_h, fill=colors.white)
    c.setFillColor(TEXT_MUTED)
    c.setFont("Helvetica", 9)
    c.drawString(tot_x + 3 * mm, y - 6 * mm, "Total líquido")
    c.drawRightString(tot_x + tot_w - 3 * mm, y - 6 * mm, _fmt(doc.subtotal))
    c.drawString(tot_x + 3 * mm, y - 11 * mm, "Descontos")
    c.drawRightString(tot_x + tot_w - 3 * mm, y - 11 * mm, _fmt(doc.desconto_global_valor))
    c.drawString(tot_x + 3 * mm, y - 16 * mm, "IVA")
    c.drawRightString(tot_x + tot_w - 3 * mm, y - 16 * mm, _fmt(doc.total_iva))

    c.setFillColor(ACCENT)
    c.rect(tot_x, y - tot_h, tot_w, 8 * mm, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(tot_x + 3 * mm, y - tot_h + 2.5 * mm, "Total (MZN)")
    c.drawRightString(tot_x + tot_w - 3 * mm, y - tot_h + 2.5 * mm, _fmt(doc.total))

    # Dados bancários (novo — multi-conta)
    y = y - tot_h - 6 * mm
    y = _draw_dados_bancarios(c, empresa, MARGIN, y, PAGE_W - 2 * MARGIN)

    obs_y = y - 2 * mm
    obs_box_h = 16 * mm
    _draw_caixa(c, MARGIN, obs_y - obs_box_h, PAGE_W - 2 * MARGIN, obs_box_h, fill=colors.white)
    c.setFillColor(TEXT_MUTED)
    c.setFont("Helvetica-Bold", 8)
    c.drawString(MARGIN + 3 * mm, obs_y - 5 * mm, "OBSERVAÇÕES")
    c.setFillColor(TEXT)
    c.setFont("Helvetica", 8)
    if doc.observacoes:
        txt = c.beginText(MARGIN + 3 * mm, obs_y - 9 * mm)
        txt.setFont("Helvetica", 8)
        for linha_txt in doc.observacoes.splitlines()[:3]:
            txt.textLine(linha_txt[:120])
        c.drawText(txt)

    y = obs_y - obs_box_h - 4 * mm
    c.setFillColor(TEXT_MUTED)
    c.setFont("Helvetica-Oblique", 8.5)
    c.drawString(MARGIN, y, "Valor por extenso: " + valor_por_extenso(doc.total))

    if empresa and empresa.designacao:
        c.setFillColor(TEXT_MUTED)
        c.setFont("Helvetica", 8)
        nome = empresa.designacao
        if len(nome) > 80:
            nome = nome[:77] + "..."
        c.drawString(MARGIN, MARGIN + 6 * mm, nome)

    y = MARGIN + 6 * mm
    _draw_linha(c, MARGIN, y - 1 * mm, PAGE_W - MARGIN, color=BORDER, w=0.5)
    c.setFillColor(TEXT_MUTED)
    c.setFont("Helvetica", 7.5)
    c.drawString(MARGIN, y - 5 * mm, "Processado por computador · SGE - FATURAÇÃO")
    c.drawRightString(PAGE_W - MARGIN, y - 5 * mm, f"Página 1 de 1 ({via})")


def _desenhar_recibo(
    c, doc: Documento, empresa: Empresa | None, via: str,
    origem_doc: Documento | None = None,
    pagamentos: list | None = None,
) -> None:
    y = PAGE_H - MARGIN
    y = _desenhar_cabecalho(c, doc, empresa, via, y)

    cli_extras = []
    if doc.cliente_numero:
        cli_extras.append(f"N.º Cliente: {doc.cliente_numero}")
    if doc.cliente_contacto:
        cli_extras.append(f"Contacto: {doc.cliente_contacto}")
    n_cli = 3 + len(cli_extras)

    # Agrupa os pagamentos por método
    por_metodo: dict[str, dict] = defaultdict(lambda: {"n": 0, "total": Decimal("0")})
    if pagamentos:
        for p in pagamentos:
            metodo = getattr(p, "metodo_pagamento", None)
            nome = getattr(metodo, "nome", None) or "Outro"
            por_metodo[nome]["n"] += 1
            por_metodo[nome]["total"] += Decimal(str(p.valor))

    n_pag = max(len(por_metodo), 2)

    box_h = _altura_caixa(n_cli, n_pag + 1)
    box_y = y - box_h
    box_w = (PAGE_W - 2 * MARGIN - 6 * mm) / 2
    box_cli_x = MARGIN
    box_doc_x = MARGIN + box_w + 6 * mm

    header_y = box_y + box_h - 4 * mm

    # --- RECEBEMOS DE ---
    _draw_caixa(c, box_cli_x, box_y, box_w, box_h, fill=colors.white)
    c.setFillColor(HEADER_BG)
    c.rect(box_cli_x, header_y, box_w, 4 * mm, fill=1, stroke=0)
    c.setFillColor(TEXT_MUTED)
    c.setFont("Helvetica-Bold", 8)
    c.drawString(box_cli_x + 3 * mm, header_y + 1.3 * mm, "RECEBEMOS DE")
    info_y = header_y - 4.5 * mm
    c.setFillColor(TEXT)
    c.setFont("Helvetica-Bold", 10)
    c.drawString(box_cli_x + 3 * mm, info_y, doc.cliente_nome or "")
    info_y -= 4 * mm
    c.setFont("Helvetica", 8.5)
    c.drawString(box_cli_x + 3 * mm, info_y, doc.cliente_morada or "")
    info_y -= 4 * mm
    c.drawString(box_cli_x + 3 * mm, info_y, f"NUIT {doc.cliente_nuit or ''}")
    info_y -= 4 * mm
    c.setFont("Helvetica", 8)
    for extra in cli_extras:
        c.drawString(box_cli_x + 3 * mm, info_y, extra)
        info_y -= 4 * mm

    # --- MEIOS DE PAGAMENTO ---
    _draw_caixa(c, box_doc_x, box_y, box_w, box_h, fill=colors.white)
    c.setFillColor(HEADER_BG)
    c.rect(box_doc_x, header_y, box_w, 4 * mm, fill=1, stroke=0)
    c.setFillColor(TEXT_MUTED)
    c.setFont("Helvetica-Bold", 8)
    c.drawString(box_doc_x + 3 * mm, header_y + 1.3 * mm, "MEIOS DE PAGAMENTO")

    info_y = header_y - 4 * mm
    c.setFillColor(TEXT)
    c.setFont("Helvetica", 8)
    c.drawString(box_doc_x + 3 * mm, info_y, f"Data: {doc.data_documento.strftime('%d/%m/%Y') if doc.data_documento else ''}")
    info_y -= 4 * mm

    if por_metodo:
        for nome, dados in por_metodo.items():
            c.setFillColor(TEXT)
            c.drawString(box_doc_x + 3 * mm, info_y, nome)
            c.drawRightString(
                box_doc_x + box_w - 3 * mm, info_y,
                _fmt(dados["total"]) + " MZN",
            )
            info_y -= 4 * mm
    else:
        c.drawString(box_doc_x + 3 * mm, info_y, "Moeda: MZN")
        info_y -= 4 * mm

    # --- DADOS BANCÁRIOS DA TRANSAÇÃO (por pagamento) ---
    if pagamentos:
        info_y -= 2 * mm
        c.setFillColor(TEXT_MUTED)
        c.setFont("Helvetica-Bold", 8)
        c.drawString(box_doc_x + 3 * mm, info_y, "DADOS BANCÁRIOS DA TRANSAÇÃO")
        info_y -= 4 * mm
        c.setFont("Helvetica", 7.5)
        for p in pagamentos:
            metodo = getattr(p, "metodo_pagamento", None)
            nome_metodo = getattr(metodo, "nome", None) or "Outro"

            # Banco de origem
            if p.banco_origem:
                c.setFillColor(TEXT_MUTED)
                c.drawString(box_doc_x + 3 * mm, info_y, "Banco de origem:")
                c.setFillColor(TEXT)
                c.drawString(box_doc_x + 35 * mm, info_y, p.banco_origem)
                info_y -= 3.5 * mm

            # Banco beneficiário (conta da startup)
            banco_destino = getattr(p, "banco_destino", None)
            if banco_destino:
                c.setFillColor(TEXT_MUTED)
                c.drawString(box_doc_x + 3 * mm, info_y, "Banco beneficiário:")
                c.setFillColor(TEXT)
                dest_info = f"{banco_destino.banco} - {banco_destino.titular} - {banco_destino.conta}"
                if banco_destino.nib:
                    dest_info += f" - NIB: {banco_destino.nib}"
                c.drawString(box_doc_x + 35 * mm, info_y, dest_info)
                info_y -= 3.5 * mm

            # Data da transferência/cheque
            if p.data_pagamento:
                c.setFillColor(TEXT_MUTED)
                c.drawString(box_doc_x + 3 * mm, info_y, "Data:")
                c.setFillColor(TEXT)
                c.drawString(box_doc_x + 35 * mm, info_y, p.data_pagamento.strftime("%d/%m/%Y"))
                info_y -= 3.5 * mm

            # Referência da transferência/nº cheque
            if p.referencia:
                c.setFillColor(TEXT_MUTED)
                c.drawString(box_doc_x + 3 * mm, info_y, "Referência/Nº cheque:")
                c.setFillColor(TEXT)
                c.drawString(box_doc_x + 35 * mm, info_y, p.referencia)
                info_y -= 5 * mm
            else:
                info_y -= 2 * mm

    # --- DOCUMENTOS LIQUIDADOS ---
    y = box_y - 6 * mm
    c.setFillColor(TEXT)
    c.setFont("Helvetica-Bold", 9)
    c.drawString(MARGIN, y, "DOCUMENTOS LIQUIDADOS")

    y -= 4 * mm
    col_widths = [40 * mm, 30 * mm, 30 * mm, None, None]
    col_widths[3] = 30 * mm
    col_widths[4] = PAGE_W - 2 * MARGIN - sum(w for w in col_widths if w)
    headers = ["Documento", "Data", "Vencimento", "Total", "Valor liquidado"]

    th = 8 * mm
    c.setFillColor(ACCENT)
    c.rect(MARGIN, y - th, PAGE_W - 2 * MARGIN, th, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 8)
    x = MARGIN
    for w, h in zip(col_widths, headers):
        if h in ("Total", "Valor liquidado"):
            c.drawRightString(x + w - 2 * mm, y - th + 2.5 * mm, h)
        else:
            c.drawString(x + 2 * mm, y - th + 2.5 * mm, h)
        x += w
    y -= th

    c.setFillColor(TEXT)
    c.setFont("Helvetica", 8)
    for idx, linha in enumerate(doc.linhas):
        rh = 7 * mm
        if idx % 2 == 1:
            c.setFillColor(colors.HexColor("#F6F8FB"))
            c.rect(MARGIN, y - rh, PAGE_W - 2 * MARGIN, rh, fill=1, stroke=0)
            c.setFillColor(TEXT)

        x = MARGIN
        c.drawString(x + 2 * mm, y - rh + 2.4 * mm, linha.codigo or "")
        x += col_widths[0]
        c.drawString(x + 2 * mm, y - rh + 2.4 * mm, doc.data_documento.strftime("%d/%m/%Y") if doc.data_documento else "")
        x += col_widths[1]
        c.drawString(x + 2 * mm, y - rh + 2.4 * mm, "")
        x += col_widths[2]
        c.drawRightString(x + col_widths[3] - 2 * mm, y - rh + 2.4 * mm, _fmt(linha.total_linha))
        x += col_widths[3]
        c.drawRightString(x + col_widths[4] - 2 * mm, y - rh + 2.4 * mm, _fmt(linha.total_linha))

        y -= rh
        _draw_linha(c, MARGIN, y, PAGE_W - MARGIN, color=BORDER, w=0.3)

    # --- Total recebido ---
    y -= 10 * mm
    tot_w = 90 * mm
    tot_x = PAGE_W - MARGIN - tot_w
    tot_h = 10 * mm

    c.setFillColor(ACCENT)
    c.rect(tot_x, y - tot_h, tot_w, tot_h, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 10)
    c.drawString(tot_x + 4 * mm, y - tot_h + 3.5 * mm, "Total recebido (MZN)")
    c.drawRightString(tot_x + tot_w - 4 * mm, y - tot_h + 3.5 * mm, _fmt(doc.total))

    # --- Valor por extenso ---
    y = y - tot_h - 8 * mm
    c.setFillColor(TEXT_MUTED)
    c.setFont("Helvetica-Oblique", 8.5)
    c.drawString(MARGIN, y, "Valor por extenso: " + valor_por_extenso(doc.total))

    # =====================================================================
    # DADOS BANCÁRIOS perto do fim + ASSINATURAS acima deles
    # =====================================================================
    # 1. Altura necessária para os dados bancários
    bank_h = 0.0
    if empresa and empresa.contas_bancarias:
        n = len([c2 for c2 in empresa.contas_bancarias if getattr(c2, "ativo", True)])
        if n > 0:
            bank_h = 8 * mm + 14 * mm * n + 2 * mm
    elif empresa and (empresa.banco or empresa.nib or empresa.conta):
        bank_h = 14 * mm

    # 2. Posição: acima do nome do emitente + rodapé
    bank_bottom = MARGIN + 12 * mm
    bank_top = bank_bottom + bank_h

    if bank_h > 0:
        _draw_dados_bancarios(c, empresa, MARGIN, bank_top, PAGE_W - 2 * MARGIN)

    # 3. Assinaturas: 10mm acima dos dados bancários (ou na posição original)
    sig_y = max(bank_top + 10 * mm, MARGIN + 25 * mm)

    _draw_linha(c, MARGIN, sig_y, MARGIN + 80 * mm, color=BORDER)
    c.setFillColor(TEXT_MUTED)
    c.setFont("Helvetica", 8)
    c.drawCentredString(MARGIN + 40 * mm, sig_y - 4 * mm, "Assinatura do recebedor")

    _draw_linha(c, PAGE_W - MARGIN - 80 * mm, sig_y, PAGE_W - MARGIN, color=BORDER)
    c.drawCentredString(PAGE_W - MARGIN - 40 * mm, sig_y - 4 * mm, "Carimbo da empresa")

    # 4. Nome do emitente
    if empresa and empresa.designacao:
        c.setFillColor(TEXT_MUTED)
        c.setFont("Helvetica", 8)
        nome = empresa.designacao
        if len(nome) > 80:
            nome = nome[:77] + "..."
        c.drawString(MARGIN, MARGIN + 6 * mm, nome)

    # 5. Rodapé
    y = MARGIN
    _draw_linha(c, MARGIN, y + 4 * mm, PAGE_W - MARGIN, color=ACCENT, w=1)
    c.setFillColor(TEXT_MUTED)
    c.setFont("Helvetica", 7.5)
    c.drawString(MARGIN, y, "Processado por computador · SGE - FATURAÇÃO")
    c.drawRightString(PAGE_W - MARGIN, y, "Página 1 de 1")

def gerar_pdf_documento(
    doc: Documento,
    empresa: Empresa | None,
    origem_doc: Documento | None = None,
    pagamentos: list | None = None,
) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    c.setTitle(f"{doc.numero_formatado or 'Rascunho'}")
    c.setAuthor(empresa.designacao if empresa else "Genesis")

    tipo_str = doc.tipo_documento.value if hasattr(doc.tipo_documento, "value") else str(doc.tipo_documento)
    c.setSubject(tipo_str)

    if tipo_str == "RC":
        _desenhar_recibo(c, doc, empresa, "ORIGINAL", origem_doc=origem_doc, pagamentos=pagamentos)
        c.showPage()
        _desenhar_recibo(c, doc, empresa, "DUPLICADO", origem_doc=origem_doc, pagamentos=pagamentos)
    else:
        _desenhar_pagina(c, doc, empresa, "ORIGINAL", origem_doc=origem_doc)
        c.showPage()
        _desenhar_pagina(c, doc, empresa, "DUPLICADO", origem_doc=origem_doc)

    c.showPage()
    c.save()
    return buf.getvalue()

def gerar_pdf_fecho_caixa(fecho, empresa) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.pdfgen import canvas
    import io

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    c.setTitle(f"Fecho de Caixa - {fecho.data}")

    PAGE_W, PAGE_H = A4
    MARGIN = 15 * mm
    y = PAGE_H - MARGIN

    # Cabeçalho simples
    c.setFillColor(ACCENT)
    c.setFont("Helvetica-Bold", 14)
    c.drawString(MARGIN, y - 5 * mm, "FECHO DE CAIXA")
    
    c.setFillColor(TEXT_MUTED)
    c.setFont("Helvetica", 9)
    c.drawRightString(PAGE_W - MARGIN, y - 5 * mm, f"Data: {fecho.data.strftime('%d/%m/%Y') if hasattr(fecho.data, 'strftime') else fecho.data}")
    
    if empresa:
        c.setFillColor(TEXT)
        c.setFont("Helvetica-Bold", 10)
        c.drawString(MARGIN, y - 12 * mm, empresa.designacao)
        c.setFont("Helvetica", 8)
        c.drawString(MARGIN, y - 16 * mm, f"NUIT: {empresa.nuit}")
        c.drawString(MARGIN, y - 20 * mm, empresa.morada)

    y -= 30 * mm
    _draw_linha(c, MARGIN, y, PAGE_W - MARGIN, color=ACCENT, w=1)
    y -= 10 * mm

    # Dados
    c.setFillColor(TEXT)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(MARGIN, y, "Resumo por Método de Pagamento")
    y -= 8 * mm

    # Tabela
    col_widths = [120 * mm, 50 * mm]
    headers = ["Método", "Total (MZN)"]
    
    c.setFillColor(HEADER_BG)
    c.rect(MARGIN, y - 7 * mm, PAGE_W - 2 * MARGIN, 7 * mm, fill=1, stroke=0)
    c.setFillColor(TEXT)
    c.setFont("Helvetica-Bold", 9)
    c.drawString(MARGIN + 3 * mm, y - 5 * mm, headers[0])
    c.drawRightString(PAGE_W - MARGIN - 3 * mm, y - 5 * mm, headers[1])
    y -= 7 * mm

    c.setFont("Helvetica", 9)
    
    metodos = [
        ("Numerário", fecho.total_numerario),
        ("Transferência", fecho.total_transferencia),
        ("Cartão", fecho.total_cartao),
        ("M-Pesa", fecho.total_mpesa),
        ("e-Mola", fecho.total_emola),
        ("Cheque", fecho.total_cheque),
    ]
    
    # Correção: usar Decimal desde o início
    total_geral = Decimal("0")
    for label, valor in metodos:
        val_dec = Decimal(str(valor)) if valor else Decimal("0")
        total_geral += val_dec
        
        c.drawString(MARGIN + 3 * mm, y - 5 * mm, label)
        c.drawRightString(PAGE_W - MARGIN - 3 * mm, y - 5 * mm, _fmt(val_dec))
        y -= 7 * mm
        _draw_linha(c, MARGIN, y, PAGE_W - MARGIN, color=BORDER, w=0.3)

    # Total Geral
    y -= 5 * mm
    c.setFillColor(ACCENT)
    c.rect(MARGIN, y - 10 * mm, PAGE_W - 2 * MARGIN, 10 * mm, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(MARGIN + 3 * mm, y - 7 * mm, "Total Geral")
    c.drawRightString(PAGE_W - MARGIN - 3 * mm, y - 7 * mm, _fmt(total_geral))

    # Estado e Observações
    c.setFillColor(TEXT)
    c.setFont("Helvetica-Bold", 10)
    c.drawString(MARGIN, y, f"Estado: {fecho.estado.upper()}")
    
    if hasattr(fecho, 'observacoes') and fecho.observacoes:
        y -= 8 * mm
        c.setFont("Helvetica-Bold", 9)
        c.drawString(MARGIN, y, "Observações:")
        c.setFont("Helvetica", 9)
        txt = c.beginText(MARGIN + 3 * mm, y - 5 * mm)
        for line in fecho.observacoes.splitlines():
            txt.textLine(line)
        c.drawText(txt)

    y = MARGIN + 15 * mm
    _draw_linha(c, MARGIN, y, MARGIN + 60 * mm, color=BORDER)
    c.setFont("Helvetica", 8)
    c.drawCentredString(MARGIN + 30 * mm, y - 4 * mm, "Assinatura do responsável")
    
    c.drawRightString(PAGE_W - MARGIN, MARGIN, "Processado por computador - SGE")
    c.drawRightString(PAGE_W - MARGIN, MARGIN - 4 * mm, "Página 1 de 1")

    c.save()
    return buf.getvalue()