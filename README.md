# What is a home in France worth?

Tap the map, choose the size, get the price a home really sells for, with a low-high range and real sales nearby.

| Tested on 349,352 sales, January-June 2026 | Town average per m² | CatBoost |
|---|---|---|
| Typical (median) error | 20.5% | **15.8%** |
| Less than 20% away from the real price | 49.1% | **59.7%** |

## Run it on your computer

You need Python 3.12. In this folder:

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn backend.app:app --port 8000
```

Then open http://localhost:8000. To train again, run the tests or open the notebook:

```bash
pip install -r requirements-train.txt
python train/train.py            # downloads the data into data/raw
pytest
```

Training downloads about 380 MB, needs 10 GB of RAM and 16 minutes on 4 cores.

## Data

"Demandes de valeurs foncières" (DVF), French Ministry of Finance, Licence Ouverte 2.0:
https://www.data.gouv.fr/datasets/demandes-de-valeurs-foncieres/, read from a Parquet copy on Hugging Face.
4,128,268 sales of one home, July 2021 - June 2026. The app keeps a sample of recent sales with the position rounded to
about 100 m and no address; answers that show them are marked `noindex`, as the DVF rules ask.

## Limits

Condition, floor and view are not in the records. Alsace, Moselle and Mayotte are missing. Not an official valuation.

Code: MIT, Jamshid Erkinov. Live: https://jamshidbek-ml.work/house-price
