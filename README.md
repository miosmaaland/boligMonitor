# 🏠 BoligMonitor

BoligMonitor er en datadrevet webapplikasjon som kombinerer offentlig boligprisstatistikk og styringsrenten fra Norges Bank for å gi brukeren innsikt i boligmarkedet.

Prosjektet demonstrerer en komplett data pipeline fra innhenting av rådata til visualisering i et interaktivt dashboard.

---

## Features

- Henter boligprisdata fra SSB
- Henter styringsrente fra Norges Bank
- Lagrer data i PostgreSQL
- UPSERT-støtte slik at pipelinen kan kjøres flere ganger
- Interaktivt Streamlit-dashboard
- Filtrering på region og boligtype
- Visualisering av boligprisutvikling
- Visning av styringsrente
- Beregning av kvartalsvis og årlig prisendring
- Innebygget lånekalkulator

---

## Arkitektur

```
                +------------------+
                |      SSB API     |
                +------------------+
                         |
                         |
                +------------------+
                | Python Ingestion |
                +------------------+
                         |
                         |
                +------------------+
                |   PostgreSQL     |
                +------------------+
                         |
                         |
                +------------------+
                |    Streamlit     |
                +------------------+
                         |
                         |
                    End User
```

---

## Stack

| Component | Technology |
|-----------|------------|
| Language | Python 3.12 |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Data Processing | Pandas |
| Dashboard | Streamlit |
| Charts | Plotly |
| Containerization | Docker |
| Environment | python-dotenv |

---

## Struktur

```
boligmonitor/

│
├── app/
│   └── streamlit_app.py
│
├── ingestion/
│   ├── database.py
│   ├── fetch_ssb.py
│   ├── fetch_interest_rates.py
│   └── run_pipeline.py
│
├── sql/
│   └── init.sql
│
├── docker-compose.yml
├── requirements.txt
├── .env.example
└── README.md
```

---

## Data Pipeline

### 1. Hent

Data hentes fra

- Statistisk sentralbyrå (SSB)
- Norges Bank

### 2. Transformere

Data normaliseres til et felles format.

Eksempel:

| period | region | housing_type | price_index |
|---------|--------|--------------|------------:|
| 2024K1 | Oslo | Leilighet | 153.4 |

---

### 3. Load

Data lagres i PostgreSQL.

Ved innlasting brukes PostgreSQL UPSERT slik at eksisterende rader oppdateres fremfor å dupliseres.

---

### 4. Visualize

Dashboardet leser data direkte fra databasen og presenterer

- nøkkeltall
- tidsserier
- prisutvikling
- styringsrente
- lånekalkulator

---

## Kjøre appen

### Klone repository

```bash
git clone https://github.com/<your-user>/boligmonitor.git

cd boligmonitor
```

---

### Lage virtual environment

```bash
python -m venv .venv

source .venv/bin/activate
```

Windows

```powershell
.venv\Scripts\activate
```

---

### Installere dependencies

```bash
pip install -r requirements.txt
```

---

### Konfigurere environment

Copy

```text
.env.example
```

to

```text
.env
```

---

### Start PostgreSQL

```bash
docker compose up -d
```

---

### Load data

```bash
python -m ingestion.run_pipeline
```

---

### Start dashboard

```bash
python -m streamlit run app/streamlit_app.py
```

---





