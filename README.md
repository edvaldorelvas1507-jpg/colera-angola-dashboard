# 🩺 Cholera Surveillance Dashboard (Angola, 2025)

Interactive epidemiological dashboard built with **Python, Streamlit, pandas and Altair**.
It turns a line list of cholera notifications (one row per case) into an epidemic curve, geographic breakdowns,
descriptive statistics and a ready-to-send PDF report.

> **Data note:** this repository contains **synthetic demonstration data only** (randomly generated, see
> `gerar_dados_demo.py`). The app was designed around the structure of a real notification database, which is
> confidential and is **not** included. When the real Excel file is present locally, the app uses it automatically.

**Live demo:** [Open the dashboard](https://colera-angola-dashboard-nq3ppfxpnwsfankvq8xsp7.streamlit.app/) (synthetic data)

![Epidemic curve (synthetic demo data)](docs/curva.png)

## What it does

| Tab | Question it answers |
|---|---|
| 📈 Epidemic curve | *When?* Cases by epidemiological week / day / month, coloured by outcome, sex, age group or province |
| 🗺️ Geography | *Where?* Cases, deaths and case-fatality rate (CFR) by province and municipality |
| 👥 Profile | *Who?* Age and sex distribution, CFR by age group |
| 💧 Risk factors | *Why?* Water source, sanitation, dehydration level, rapid test result |
| 🏥 Outcomes | *What happened next?* Discharged, hospitalised, hospital vs community deaths |
| 📊 Statistics | Mean, standard deviation, median by province/municipality; one-click text summary |
| 📑 Report | One-click **PDF epidemiological report** respecting the active filters |

Other features: sidebar filters (province, municipality, sex, age group, outcome, period), KPI cards,
CSV downloads, and **live refresh**: when the source Excel file is saved, the dashboard updates by itself.

## Run it locally

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

To regenerate the synthetic data: `python gerar_dados_demo.py`.

## Tech stack

Python · Streamlit · pandas · Altair · Matplotlib · fpdf2 · openpyxl

## Author

Edvaldo Relvas Jr · [GitHub](https://github.com/edvaldorelvas1507-jpg)

---

# 🇵🇹 Português

Painel epidemiológico interativo feito com **Python, Streamlit e pandas**. Transforma um registo de notificações de
cólera (uma linha por caso) em curva epidémica, análise geográfica, estatísticas descritivas e um informe em PDF.

> **Dados:** este repositório contém apenas **dados sintéticos de demonstração**. Os dados reais de notificação
> são confidenciais e não estão incluídos. Se o ficheiro Excel real existir localmente, a app usa-o automaticamente.

**Funcionalidades:** filtros (província, município, sexo, faixa etária, desfecho, período), indicadores,
curva epidémica, letalidade por zona, fatores de risco, estatísticas (média, desvio padrão, mediana),
informe em PDF e atualização automática quando o Excel é guardado.
