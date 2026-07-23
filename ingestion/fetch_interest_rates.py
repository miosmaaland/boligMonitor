from io import BytesIO
import logging

import pandas as pd
import requests

logger = logging.getLogger(__name__)

# Offisiell nedlastingslenke kan endres.
# Finn lenken under «Daglige data (csv)» på Norges Banks side
# dersom denne ikke lenger fungerer.
DAILY_RATE_CSV_URL = (
    "https://data.norges-bank.no/api/data/"
    "IR/B.KPRA..?format=csv"
)

REQUEST_TIMEOUT_SECONDS = 30


def fetch_interest_rates() -> pd.DataFrame:
    logger.info("Henter styringsrente fra Norges Bank")

    response = requests.get(
        DAILY_RATE_CSV_URL,
        timeout=REQUEST_TIMEOUT_SECONDS,
        headers={
            "Accept": "text/csv",
            "User-Agent": "boligmonitor/0.1",
        },
    )
    response.raise_for_status()

    raw = read_csv_response(response.content)

    logger.info(
        "Mottok %s renterader og kolonnene %s",
        len(raw),
        list(raw.columns),
    )

    return normalize_interest_rates(raw)


def read_csv_response(content: bytes) -> pd.DataFrame:
    """
    Norges Banks CSV-format kan bruke komma eller semikolon.
    Pandas forsøker derfor å oppdage separatoren automatisk.
    """

    return pd.read_csv(
        BytesIO(content),
        sep=None,
        engine="python",
    )


def normalize_interest_rates(
    raw: pd.DataFrame,
) -> pd.DataFrame:
    df = raw.copy()

    df.columns = [
        str(column).strip()
        for column in df.columns
    ]

    date_column = find_column(
        df,
        candidates=[
            "TIME_PERIOD",
            "date",
            "dato",
            "month",
        ],
    )

    rate_column = find_column(
        df,
        candidates=[
            "OBS_VALUE",
            "policy rate",
            "styringsrente",
        ],
    )

    result = df[
        [date_column, rate_column]
    ].rename(
        columns={
            date_column: "rate_date",
            rate_column: "policy_rate",
        }
    )

    result["rate_date"] = pd.to_datetime(
        result["rate_date"],
        errors="coerce",
    ).dt.date

    result["policy_rate"] = (
        result["policy_rate"]
        .astype(str)
        .str.replace(",", ".", regex=False)
    )

    result["policy_rate"] = pd.to_numeric(
        result["policy_rate"],
        errors="coerce",
    )

    result = result.dropna(
        subset=["rate_date", "policy_rate"]
    )

    result = result.drop_duplicates(
        subset=["rate_date"],
        keep="last",
    )

    return result.sort_values(
        "rate_date"
    ).reset_index(drop=True)


def find_column(
    df: pd.DataFrame,
    candidates: list[str],
) -> str:
    for column in df.columns:
        normalized = column.lower()

        if any(
            candidate.lower() in normalized
            for candidate in candidates
        ):
            return column

    raise ValueError(
        f"Fant ikke forventet kolonne blant {candidates}. "
        f"Tilgjengelige kolonner: {list(df.columns)}"
    )


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    rates = fetch_interest_rates()

    print(rates.tail())
    print(rates.dtypes)
    print(f"Antall rader: {len(rates)}")