"""Gera dados SINTÉTICOS (inventados) com a mesma estrutura do Excel real de cólera.

Serve para mostrar a app a quem não pode ver os dados reais de notificação.
Nada aqui provém de casos reais: apenas os nomes de províncias e municípios (informação geográfica pública).
Uso:  python gerar_dados_demo.py
"""
import numpy as np
import pandas as pd

rng = np.random.default_rng(42)
N = 6000

GEO = {"Bengo": ["Ambriz", "Barra Do Dande", "Bula Atumba", "Dande", "Muxaluando", "Nambuangongo", "Pango Aluquem", "Panguila", "Piri", "Quibaxe", "Ucua"], "Benguela": ["Baia Farta", "Balombo", "Benguela", "Biopio", "Bocoio", "Bolonguera", "Caimbambo", "Canhamela", "Capupa", "Catengue", "Catumbela", "Chila", "Chongoroi", "Cubal", "Dombe Grande", "Egito Praia", "Ganda", "Iambala", "Lobito", "Navegantes"], "Bie": ["Andulo"], "Cabinda": ["Belize", "Cabinda", "Cacongo", "Liambo", "Ngoio", "Tando Zinze"], "Cuanza Norte": ["Ambaca", "Banga", "Cambambe", "Cazengo", "Cerca", "Golungo Alto", "Lucala", "Massangano", "Ngonguembo", "Quiculungo", "Samba Caju"], "Cuanza Sul": ["Amboiva", "Boa Entrada", "Conda", "Conde", "Ebo", "Gabela", "Gangula", "Gungo", "Libolo", "Munenga", "Porto Amboim", "Quibala", "Quilenda", "Quirimbo", "Seles", "Sumbe", "Waku Kungo"], "Cubango": ["Menongue"], "Cunene": ["Cuanhama", "Cuvelai", "Namacunde"], "Huambo": ["Bailundo", "Cachiungo", "Cuima", "Cunha", "Ecunha", "Huambo", "Londuimbali", "Mungo"], "Huila": ["Caconda", "Cacula", "Caluquembe", "Capelongo", "Chicomba", "Chicungo", "Chipindo", "Chituto", "Cuvango", "Dongo", "Gambos", "Hoque", "Humpata", "Jamba Mineira", "Lubango", "Matala", "Palanca", "Quilengues", "Quipungo", "Viti Vivali"], "Icolo e Bengo": ["Bom Jesus", "Cabiri", "Cabo Ledo", "Calumbo", "Catete", "Quicama", "Sequele", "Zango"], "Luanda": ["Belas", "Cacuaco", "Camama", "Cazenga", "Hoje Ya Henda", "Ingombota", "Kilamba", "Kilamba Kiaxi", "Maianga", "Mulenvos", "Mussulo", "Rangel", "Samba", "Sambizanga", "Talatona", "Viana"], "Lunda Norte": ["Cafunfo", "Capenda Camulemba", "Cassanje Calucala", "Caungula", "Cuango", "Lubalo", "Luremo", "Xa-Muteba"], "Lunda Sul": ["Cassengo", "Saurimo"], "Malanje": ["Caculama", "Cacuso", "Calandula", "Cambundi Catembo", "Cangandala", "Luquembo", "Malanje", "Muquixe", "Ngola Luiji", "Pungu A Ndongo", "Quela", "Quessua", "Xandel"], "Namibe": ["Bibala", "Cacimbas", "Lucira", "Mocamedes", "Sacomar", "Tombwa"], "Uige": ["Ambuila", "Dange Quitexe", "Maquela Do Zombo", "Milunga", "Mucaba", "Negage", "Songo", "Uige"], "Zaire": ["Mbanza Kongo", "Noqui", "Nzeto", "Quelo", "Quindenje", "Soyo", "Tomboco"]}

provincias = list(GEO)
peso_prov = rng.dirichlet(np.ones(len(provincias)) * 0.6)  # pesos inventados

# Curva epidémica inventada: subida, pico e descida
semanas = np.clip(np.round(rng.normal(15, 7, N)), 1, 43).astype(int)

prov = rng.choice(provincias, N, p=peso_prov)
mun = np.array([rng.choice(GEO[p]) for p in prov])
idade = np.clip(np.round(rng.gamma(2.2, 11, N)), 1, 90).astype(int)
sexo = rng.choice(["Masculino", "Feminino"], N, p=[0.52, 0.48])
desfecho = rng.choice(["Alta", "Internado", "Óbito hospitalar", "Óbito comunitário"], N, p=[0.955, 0.02, 0.015, 0.01])
hosp = np.where(desfecho == "Óbito comunitário", "Não", rng.choice(["Sim", "Não"], N, p=[0.97, 0.03]))

notif = pd.to_datetime("2025-01-01") + pd.to_timedelta((semanas - 1) * 7 + rng.integers(0, 7, N), unit="D")
inicio = notif - pd.to_timedelta(rng.integers(0, 4, N), unit="D")

df = pd.DataFrame({
    "ID": np.arange(1, N + 1),
    "Data_Inicio_Sintomas": inicio,
    "Data_Notificacao": notif,
    "Semana_Epi": semanas,
    "Ano_Semana": [f"2025-S{s:02d}" for s in semanas],
    "Mes": notif.strftime("%Y-%m"),
    "Sexo": sexo,
    "Idade": idade,
    "Faixa_Etaria": pd.cut(idade, [-1, 4, 14, 24, 49, 200], labels=["0-4", "5-14", "15-24", "25-49", "50+"]).astype(str),
    "Provincia": prov,
    "Municipio": mun,
    "Hospitalizado": hosp,
    "Desfecho": desfecho,
    "Obito": 0,
    "Desidratacao": rng.choice(["Ligeira", "Moderada", "Grave", "S/I"], N, p=[0.2, 0.35, 0.2, 0.25]),
    "Fonte_Agua": rng.choice(["Rio", "Cacimba", "Tratada", "Torneira", "Outra fonte", "S/I"], N, p=[0.25, 0.15, 0.12, 0.08, 0.1, 0.3]),
    "Defecacao": rng.choice(["Céu aberto", "Latrina", "Casa de banho/WC", "Outro", "S/I"], N, p=[0.32, 0.12, 0.18, 0.03, 0.35]),
    "Resultado_TDR": rng.choice(["Positivo", "Negativo", "Inconclusivo", "Não feito", "S/I"], N, p=[0.25, 0.02, 0.02, 0.2, 0.51]),
})
df["Obito"] = df["Desfecho"].str.contains("Óbito").astype(int)
df.to_excel("demo_data/Colera_demo_sintetico.xlsx", sheet_name="Casos", index=False)
print("Gerado:", df.shape)
