import pandas as pd
import plotly.express as px
import streamlit as st
from sqlalchemy import text

from ingestion.database import get_engine


st.set_page_config(
    page_title="Boligpris- og rentemonitor",
    page_icon="🏠",
    layout="wide",
)


@st.cache_data(ttl=300)
def load_house_prices() -> pd.DataFrame:
    query = text(
        """
        SELECT
            period,
            region,
            housing_type,
            price_index
        FROM raw_house_prices
        ORDER BY
            region,
            housing_type,
            period
        """
    )

    return pd.read_sql(
        query,
        get_engine(),
    )


@st.cache_data(ttl=300)
def load_interest_rates() -> pd.DataFrame:
    query = text(
        """
        SELECT
            rate_date,
            policy_rate
        FROM raw_interest_rates
        ORDER BY rate_date
        """
    )

    return pd.read_sql(
        query,
        get_engine(),
    )


def monthly_payment(
    principal: float,
    annual_rate: float,
    years: int,
) -> float:
    number_of_payments = years * 12

    if principal <= 0:
        return 0.0

    if annual_rate == 0:
        return principal / number_of_payments

    monthly_rate = annual_rate / 100 / 12

    return (
        principal
        * monthly_rate
        * (1 + monthly_rate) ** number_of_payments
        / (
            (1 + monthly_rate) ** number_of_payments
            - 1
        )
    )


st.title("Boligpris- og rentemonitor")

try:
    house_prices = load_house_prices()
    interest_rates = load_interest_rates()
except Exception as error:
    st.error(
        "Kunne ikke lese data fra databasen. "
        "Kontroller at PostgreSQL kjører og at pipelinen "
        "har blitt kjørt."
    )
    st.exception(error)
    st.stop()


if house_prices.empty:
    st.warning(
        "Databasen inneholder ingen boligprisdata. "
        "Kjør `python -m ingestion.run_pipeline`."
    )
    st.stop()


regions = sorted(
    house_prices["region"]
    .dropna()
    .unique()
    .tolist()
)

selected_region = st.sidebar.selectbox(
    "Region",
    options=regions,
)

region_data = house_prices[
    house_prices["region"] == selected_region
]

housing_types = sorted(
    region_data["housing_type"]
    .dropna()
    .unique()
    .tolist()
)

selected_housing_type = st.sidebar.selectbox(
    "Boligtype",
    options=housing_types,
)

filtered_prices = region_data[
    region_data["housing_type"]
    == selected_housing_type
].copy()

filtered_prices = filtered_prices.sort_values(
    "period"
)

filtered_prices["quarterly_change_pct"] = (
    filtered_prices["price_index"]
    .pct_change(periods=1)
    .mul(100)
)

filtered_prices["yearly_change_pct"] = (
    filtered_prices["price_index"]
    .pct_change(periods=4)
    .mul(100)
)


latest_price = filtered_prices.iloc[-1]

latest_rate = None

if not interest_rates.empty:
    latest_rate = interest_rates.iloc[-1]


metric_columns = st.columns(3)

metric_columns[0].metric(
    "Prisindeks",
    f"{latest_price['price_index']:.1f}",
)

quarterly_change = latest_price[
    "quarterly_change_pct"
]

metric_columns[1].metric(
    "Endring siste kvartal",
    (
        f"{quarterly_change:.1f} %"
        if pd.notna(quarterly_change)
        else "Ikke nok data"
    ),
)

yearly_change = latest_price[
    "yearly_change_pct"
]

metric_columns[2].metric(
    "Endring siste år",
    (
        f"{yearly_change:.1f} %"
        if pd.notna(yearly_change)
        else "Ikke nok data"
    ),
)


st.subheader("Boligprisutvikling")

price_figure = px.line(
    filtered_prices,
    x="period",
    y="price_index",
    markers=True,
    labels={
        "period": "Kvartal",
        "price_index": "Prisindeks",
    },
)

st.plotly_chart(
    price_figure,
    use_container_width=True,
)


if latest_rate is not None:
    st.subheader("Styringsrente")

    st.metric(
        "Siste registrerte styringsrente",
        f"{latest_rate['policy_rate']:.2f} %",
    )

    rate_figure = px.line(
        interest_rates,
        x="rate_date",
        y="policy_rate",
        labels={
            "rate_date": "Dato",
            "policy_rate": "Styringsrente",
        },
    )

    st.plotly_chart(
        rate_figure,
        use_container_width=True,
    )


st.subheader("Lånekalkulator")

calculator_columns = st.columns(3)

purchase_price = calculator_columns[0].number_input(
    "Boligpris",
    min_value=0,
    value=4_000_000,
    step=100_000,
)

equity = calculator_columns[1].number_input(
    "Egenkapital",
    min_value=0,
    value=600_000,
    step=50_000,
)

default_rate = (
    float(latest_rate["policy_rate"]) + 1.5
    if latest_rate is not None
    else 5.5
)

mortgage_rate = calculator_columns[2].number_input(
    "Estimert boliglånsrente",
    min_value=0.0,
    value=default_rate,
    step=0.1,
)

repayment_years = st.slider(
    "Nedbetalingstid",
    min_value=5,
    max_value=30,
    value=25,
)

loan_amount = max(
    float(purchase_price - equity),
    0.0,
)

payment = monthly_payment(
    principal=loan_amount,
    annual_rate=float(mortgage_rate),
    years=repayment_years,
)

result_columns = st.columns(2)

result_columns[0].metric(
    "Lånebeløp",
    f"{loan_amount:,.0f} kr".replace(",", " "),
)

result_columns[1].metric(
    "Estimert månedlig betaling",
    f"{payment:,.0f} kr".replace(",", " "),
)