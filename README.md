# Salary Reality Check — Version 1

A simple Streamlit app that compares an employee's monthly salary before and
after appraisal in INR and in USD-equivalent terms.

## Features
- INR salary hike percentage
- Historical USD/INR rate for the appraisal effective date
- Latest available USD/INR rate
- Before/after salary converted to USD
- USD-equivalent salary change percentage
- CSV download of the calculation

## Run locally

1. Install Python 3.10 or newer.
2. Open a terminal in this folder.
3. Create and activate a virtual environment (recommended).
4. Install dependencies:

   `pip install -r requirements.txt`

5. Start the app:

   `streamlit run app.py`

The app will open in your browser.

## Exchange-rate data
Version 1 uses the public Frankfurter API with ECB reference-rate data.
The rate is INR per 1 USD. If the selected appraisal date is a weekend or
holiday, the API may return the latest available prior reference rate.
The app displays the effective date actually returned by the provider.

## Version 1 scope
Industry, designation, and US appraisal benchmarks are intentionally not
included yet. They will be added in a later version after selecting a
reliable benchmark dataset and defining how occupational matches are made.

## Deployment
Push `app.py`, `requirements.txt`, and this README to a GitHub repository.
On Streamlit Community Cloud, create an app from that repository and select
`app.py` as the entry point.
