from flask import Flask, render_template, request, redirect, url_for
import pandas as pd
import os
from werkzeug.utils import secure_filename
from relatorio_pdf import gerar_pdf

app = Flask(__name__)

UPLOAD_FOLDER = 'py_scripts/relatorio_web/static/pdfs'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

COLUNAS_DESEJADAS = ["cliente", "cpf", "contato", "email", "loja",
    "marca_do_veiculo", "ano_do_modelo", "Valor_Venda", "Price", "Valor Financiado",
    "data_vencimento", "parcela", "valor_parcela", "dias_inadimplente"]

def calcular_resumo(df):
    total_clientes = len(df)
    df_inad = df[df["dias_inadimplente"] > 0]
    total_inad = len(df_inad)
    valor_total = df_inad["valor_parcela"].sum() if not df_inad.empty else 0.0
    return {
        "total_clientes": total_clientes,
        "total_inad": total_inad,
        "valor_total_atrasado": valor_total
    }

@app.route("/", methods=["GET"])
def index():
    return render_template("index.html")

@app.route("/gerar_pdf", methods=["POST"])
def gerar_pdf_route():
    if 'arquivo_excel' not in request.files:
        return redirect(url_for('index'))

    file = request.files['arquivo_excel']
    if file.filename == '':
        return redirect(url_for('index'))

    filename = secure_filename(file.filename)
    caminho_excel = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(caminho_excel)

    try:
        df = pd.read_excel(caminho_excel)
        df = df[COLUNAS_DESEJADAS]
    except Exception as e:
        return f"Erro ao ler o Excel: {e}"

    pdf_filename = f"Relatorio_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    caminho_pdf = os.path.join(app.config['UPLOAD_FOLDER'], pdf_filename)
    gerar_pdf(df, caminho_pdf)

    resumo = calcular_resumo(df)

    return render_template("index.html", resumo=resumo, pdf_path=f"pdfs/{pdf_filename}")

if __name__ == "__main__":
    app.run(debug=True)