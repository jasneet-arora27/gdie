"""Project settings in one place: indicators, database columns, splits and model inputs."""

WORLD_BANK_API_URL = "https://api.worldbank.org/v2"
WORLD_BANK_SOURCE = "World Bank World Development Indicators"
SEED = 42

# Five category tables. Each metric is one column of the table.
CATEGORIES = {
    "economy": {"title": "Economy", "table": "economy_data", "metrics": {
        "gdp_per_capita_usd": {"label": "GDP per capita (current US$)", "code": "NY.GDP.PCAP.CD"},
        "gdp_per_capita_constant_2015_usd": {"label": "GDP per capita (constant 2015 US$)", "code": "NY.GDP.PCAP.KD"},
        "gdp_growth_percent": {"label": "GDP growth (annual %)", "code": "NY.GDP.MKTP.KD.ZG"},
        "unemployment_percent": {"label": "Unemployment, total (% of labour force)", "code": "SL.UEM.TOTL.ZS"},
    }},
    "health": {"title": "Health", "table": "health_data", "metrics": {
        "life_expectancy_years": {"label": "Life expectancy at birth (years)", "code": "SP.DYN.LE00.IN"},
        "under_five_mortality_per_1000": {"label": "Under-five mortality (per 1,000 live births)", "code": "SH.DYN.MORT"},
        "health_expenditure_percent_gdp": {"label": "Current health expenditure (% of GDP)", "code": "SH.XPD.CHEX.GD.ZS"},
    }},
    "education": {"title": "Education", "table": "education_data", "metrics": {
        "adult_literacy_percent": {"label": "Adult literacy rate (% ages 15 and above)", "code": "SE.ADT.LITR.ZS"},
        "primary_enrollment_percent": {"label": "Primary school enrolment, gross (%)", "code": "SE.PRM.ENRR"},
        "secondary_enrollment_percent": {"label": "Secondary school enrolment, gross (%)", "code": "SE.SEC.ENRR"},
        "tertiary_enrollment_percent": {"label": "Tertiary school enrolment, gross (%)", "code": "SE.TER.ENRR"},
        "lower_secondary_completion_percent": {"label": "Lower secondary completion (% of relevant age group)", "code": "SE.SEC.CMPT.LO.ZS"},
    }},
    "technology": {"title": "Technology", "table": "technology_data", "metrics": {
        "internet_users_percent": {"label": "Individuals using the Internet (% of population)", "code": "IT.NET.USER.ZS"},
        "mobile_subscriptions_per_100_people": {"label": "Mobile cellular subscriptions (per 100 people)", "code": "IT.CEL.SETS.P2"},
        "research_development_expenditure_percent_gdp": {"label": "Research and development expenditure (% of GDP)", "code": "GB.XPD.RSDV.GD.ZS"},
        "fixed_broadband_per_100_people": {"label": "Fixed broadband subscriptions (per 100 people)", "code": "IT.NET.BBND.P2"},
        "electricity_access_percent": {"label": "Access to electricity (% of population)", "code": "EG.ELC.ACCS.ZS"},
    }},
    "demographics": {"title": "Demographics", "table": "demographics_data", "metrics": {
        "total_population": {"label": "Total population", "code": "SP.POP.TOTL"},
        "fertility_rate_births_per_woman": {"label": "Fertility rate (births per woman)", "code": "SP.DYN.TFRT.IN"},
        "urban_population_percent": {"label": "Urban population (% of total population)", "code": "SP.URB.TOTL.IN.ZS"},
        "population_density_per_sq_km": {"label": "Population density (people per sq. km of land area)", "code": "EN.POP.DNST"},
    }},
}

# key -> (category title, label, World Bank code), in display order
INDICATORS = {
    key: (cat["title"], m["label"], m["code"])
    for cat in CATEGORIES.values() for key, m in cat["metrics"].items()
}
CATEGORY_TITLES = [cat["title"] for cat in CATEGORIES.values()]


def label(key: str) -> str:
    return INDICATORS[key][1]


# Database column -> short name used in the machine-learning notebooks
ML_COLUMNS = {
    "life_expectancy_years": "life_expectancy",
    "under_five_mortality_per_1000": "child_mortality",
    "gdp_per_capita_constant_2015_usd": "gdp_per_capita",
    "gdp_growth_percent": "gdp_growth",
    "adult_literacy_percent": "literacy_rate",
    "secondary_enrollment_percent": "secondary_enrollment",
    "internet_users_percent": "internet_users",
    "electricity_access_percent": "electricity_access",
    "total_population": "population",
    "fertility_rate_births_per_woman": "fertility_rate",
}

# Life-expectancy model --------------------------------------------------------
# One-year-ahead: inputs in year t, target = life expectancy in year t + 1.
# Splits are by TARGET year; the model never sees later years while fitting.
SPLITS = {"train": (2001, 2012), "validation": (2013, 2015), "test": (2016, 2019), "shock": (2020, 2022)}
FIT_SPLITS = ("train", "validation")            # final model is fitted on both
EVAL_PERIODS = {"2016-2019": "test", "2020-2022": "shock"}

BASE_FEATURES = [
    "log_gdp_per_capita", "gdp_growth", "literacy_rate", "secondary_enrollment",
    "internet_users", "electricity_access", "fertility_rate", "log_population",
]
BASE_INPUTS = BASE_FEATURES + ["life_expectancy"]                    # dashboard model
EXTENDED_INPUTS = BASE_INPUTS + ["life_expectancy_change_prev", "log_child_mortality"]  # tested in notebook 03

# Country groups
CLUSTER_FEATURES = [
    "log_gdp_per_capita", "life_expectancy", "child_mortality", "secondary_enrollment",
    "internet_users", "electricity_access", "fertility_rate",
]
SNAPSHOTS = {2001: (2000, 2002), 2010: (2009, 2011), 2020: (2019, 2021)}  # 3-year averages
