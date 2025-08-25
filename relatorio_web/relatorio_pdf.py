import pandas as pd
from fpdf import FPDF
from fpdf.enums import XPos, YPos
from datetime import datetime
import matplotlib.pyplot as plt
import os
import math

LOGO_PATH = "py_scripts/relatorio_web/static/logo_altis.png"

class PDFRelatorio(FPDF):
    def __init__(self):
        super().__init__()
        self.first_page = True
        self.set_auto_page_break(auto=True, margin=15)

    def header(self):
        if self.first_page:
            try:
                self.image(LOGO_PATH, 10, 8, 35)
            except:
                pass
            self.set_font("Helvetica", "B", 16)
            self.set_text_color(0, 0, 70)
            self.cell(0, 10, "RELATÓRIO DE INADIMPLENTES",
                      new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="C")
            self.set_font("Helvetica", "", 10)
            self.set_text_color(0, 0, 0)
            self.cell(0, 8, datetime.today().strftime("Data: %d/%m/%Y"),
                      new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="R")
            self.ln(5)
            self.first_page = False

    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(120, 120, 120)
        self.cell(0, 10, f"Página {self.page_no()}", align="C")
        self.set_draw_color(0, 0, 70)
        self.rect(5, 5, 200, 287)

    def cliente_ficha(self, cliente, fill_color):
        x, y = 10, self.get_y()
        self.set_fill_color(*fill_color)
        self.rect(x, y, 190, 8, style='F')
        self.set_font("Helvetica", "B", 12)
        self.set_text_color(0, 0, 0)
        self.cell(0, 8, f"Cliente: {cliente['cliente']}",
                  new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(2)
        self.set_font("Helvetica", "", 11)

        colunas_dashboard = ["Price", "Valor Financiado", "Valor_Venda", "valor_parcela"]
        titulos_dashboard = ["FIPE", "Valor Financiado", "Valor Venda", "Valor Parcela"]
        larguras = [45, 45, 50, 50]

        self.set_font("Helvetica", "B", 11)
        for i, titulo in enumerate(titulos_dashboard):
            self.set_fill_color(0, 51, 102)
            self.set_text_color(255, 255, 255)
            self.cell(larguras[i], 6, titulo, border=1, align="C", fill=True)
        self.ln()

        self.set_font("Helvetica", "", 11)
        valores = []
        for col in colunas_dashboard:
            v = cliente.get(col, "")
            try:
                v = f"R$ {float(v):,.2f}"
            except:
                pass
            valores.append(v)

        for i, val in enumerate(valores):
            proporcao = i / (len(valores)-1) if len(valores) > 1 else 0
            r = int(180 + 75 * proporcao)
            g = int(220 - 50 * proporcao)
            b = 255 - int(100 * proporcao)
            self.set_fill_color(r, g, b)

            if colunas_dashboard[i] == "valor_parcela" and int(cliente.get("dias_inadimplente",0)) > 0:
                self.set_text_color(180, 0, 0)
            else:
                self.set_text_color(0, 0, 0)

            self.cell(larguras[i], 6, val, border=1, align="C", fill=True)

        self.set_text_color(0,0,0)
        self.ln(10)

        for coluna in ["cpf", "contato", "email", "loja", "marca_do_veiculo", "ano_do_modelo", "data_vencimento", "parcela", "dias_inadimplente"]:
            titulo = coluna.replace('_', ' ').title()
            self.set_font("Helvetica", "B", 11)
            self.cell(50, 6, f"{titulo}:", border=0)
            self.set_font("Helvetica", "", 11)

            valor = cliente.get(coluna, "")
            if coluna == "data_vencimento":
                if isinstance(valor, pd.Timestamp):
                    valor = valor.strftime("%d/%m/%Y")
                else:
                    try:
                        valor = pd.to_datetime(valor).strftime("%d/%m/%Y")
                    except:
                        pass

            self.multi_cell(140, 6, str(valor), new_x=XPos.LMARGIN, new_y=YPos.NEXT)

        try:
            valor_financiado = float(cliente.get("Valor Financiado", 0))
            valor_fipe = float(cliente.get("Price", 0))
            valor_venda = float(cliente.get("Valor_Venda", 0))

            ltv_texto = ""
            if valor_fipe > 0:  # prioridade: FIPE
                ltv = (valor_financiado / valor_fipe * 100)
                ltv_texto = f"{ltv:.2f} %"
            elif valor_venda > 0:  # fallback: Valor de Venda
                ltv = (valor_financiado / valor_venda * 100)
                ltv_texto = f"{ltv:.2f} %* (baseado no valor da venda. FIPE não encontrada)"
            else:
                ltv_texto = "Não disponível"

            self.set_font("Helvetica", "B", 11)
            self.cell(50, 6, "LTV:", border=0)
            self.set_font("Helvetica", "", 11)
            self.multi_cell(140, 6, ltv_texto, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        except:
            pass

        self.ln(2)
        self.set_draw_color(0, 0, 70)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(3)

def gerar_grafico_dias_inadimplentes(df):
    df_inadimplentes = df[df["dias_inadimplente"] > 0]
    if df_inadimplentes.empty:
        return None
    plt.figure(figsize=(6,4))
    plt.hist(df_inadimplentes["dias_inadimplente"],
             bins=range(0, df_inadimplentes["dias_inadimplente"].max()+5, 5),
             color='#003366', edgecolor='black')
    plt.title("Distribuição de dias inadimplentes", fontsize=12)
    plt.xlabel("Dias de atraso")
    plt.ylabel("Quantidade de clientes")
    plt.tight_layout()
    caminho_img = "static/grafico_dias_inadimplentes.png"
    plt.savefig(caminho_img)
    plt.close()
    return caminho_img

def gerar_resumo_faixa(df, intervalo=5):
    df_inadimplentes = df[df["dias_inadimplente"] > 0]
    if df_inadimplentes.empty:
        return pd.DataFrame()
    max_dias = df_inadimplentes["dias_inadimplente"].max()
    bins = list(range(0, int(math.ceil(max_dias/intervalo)*intervalo)+intervalo, intervalo))
    df_inadimplentes["faixa"] = pd.cut(df_inadimplentes["dias_inadimplente"], bins=bins, right=True, include_lowest=True)
    resumo = df_inadimplentes.groupby("faixa", observed=False).agg(
        clientes=("cliente", "count"),
        valor_total=("valor_parcela", "sum")
    ).reset_index()
    return resumo

def cor_gradiente(valor, max_val):
    proporcao = min(valor / max_val, 1)
    r = int(255 * proporcao)
    g = int(200 * (1 - proporcao))
    b = 255 - r
    return (r, g, b)

def gerar_pdf(df, caminho_pdf):
    pdf = PDFRelatorio()
    pdf.add_page()
    cores = [(245,245,245), (230,230,250)]
    total_inadimplentes = 0
    valor_total_atrasado = 0.0

    df_sorted = df.sort_values(by="cliente").reset_index(drop=True)

    for i, (_, row) in enumerate(df_sorted.iterrows()):
        pdf.cliente_ficha(row, fill_color=cores[i % 2])
        if int(row.get("dias_inadimplente",0)) > 0:
            total_inadimplentes += 1
            valor_total_atrasado += float(row.get("valor_parcela",0))

    pdf.set_font("Helvetica", "B", 14)
    pdf.set_text_color(0,0,70)
    pdf.ln(5)
    pdf.cell(0, 10, "Resumo Geral", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("Helvetica", "", 12)
    pdf.set_text_color(0,0,0)
    pdf.ln(2)
    pdf.cell(0, 8, f"Total de clientes inadimplentes: {total_inadimplentes}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.cell(0, 8, f"Valor total atrasado: R$ {valor_total_atrasado:,.2f}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    resumo_faixas = gerar_resumo_faixa(df, intervalo=5)
    if not resumo_faixas.empty:
        max_dias = resumo_faixas['faixa'].apply(lambda x:x.right).max()
        pdf.ln(5)
        pdf.set_font("Helvetica","B",14)
        pdf.set_text_color(0,0,70)
        pdf.cell(0,10,"Resumo por Faixa de Dias de Atraso", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.set_font("Helvetica","B",12)
        pdf.set_fill_color(0,51,102)
        pdf.set_text_color(255,255,255)
        pdf.cell(60,8,"Faixa (dias)", border=1, align="C", fill=True)
        pdf.cell(60,8,"Qtd. Clientes", border=1, align="C", fill=True)
        pdf.cell(60,8,"Valor Total (R$)", border=1, align="C", fill=True)
        pdf.ln()
        pdf.set_font("Helvetica","",12)
        for _, row in resumo_faixas.iterrows():
            faixa = str(row["faixa"])
            clientes = int(row["clientes"])
            valor_total = row["valor_total"]
            cor = cor_gradiente(row["faixa"].right,max_dias)
            pdf.set_fill_color(*cor)
            pdf.set_text_color(255,255,255)
            pdf.cell(60,8,faixa,border=1,align="C",fill=True)
            pdf.cell(60,8,str(clientes),border=1,align="C",fill=True)
            pdf.cell(60,8,f"{valor_total:,.2f}",border=1,align="C",fill=True)
            pdf.ln()
        pdf.set_text_color(0,0,0)

    grafico_path = gerar_grafico_dias_inadimplentes(df)
    if grafico_path:
        pdf.ln(5)
        pdf.image(grafico_path, x=30, w=150)
        os.remove(grafico_path)

    pdf.output(caminho_pdf)