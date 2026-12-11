# <QuakeMaster>

<QuakeMaster will analyse and visualise earthquake data from around the world, allowing users to explore patterns, magnitudes, depths, and geographical distributions of seismic activity. It is designed for students, researchers, and members of the public who want to better understand earthquakes and identify areas of higher seismic risk.>

**Data:** <The data comes from the United States Geological Survey (USGS) Earthquake Catalog API, which provides real-time and historical earthquake data worldwide, including location, magnitude, depth, date and time: https://earthquake.usgs.gov/fdsnws/event/1/query>

## Run it

```
python -m pip install -r requirements.txt
python fetch_data.py        # get the data from the API
python load_data.py         # put it in the database
streamlit run main.py       # start the app
```

To use the Ask AI page, copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and put your key in it (never upload that file).

## What is in it

| File | Job |
|---|---|
| `fetch_data.py` | gets the data from the API |
| `load_data.py` | copies it into the database |
| `main.py`, `pages/` | the Streamlit app |
| `app_model/` | the code: database, users, data, login state, AI |