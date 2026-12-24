"""BLS public API v2 client."""

import json
import os

import requests

URL = 'https://api.bls.gov/publicAPI/v2/timeseries/data/'


def year_windows(start: int, end: int) -> list[tuple[int, int]]:
    """BLS API allows 20 years per request."""

    return [(i, min(i + 19, end)) for i in range(start, end, 20)]


def post_bls(series: list[str], start: int, end: int) -> list[dict]:
    """All series from the BLS API, one entry per series per 20-year window."""

    out = []
    for startyear, endyear in year_windows(start, end):
        print(startyear, endyear)
        data = json.dumps({
            'seriesid': series,
            'startyear': str(startyear),
            'endyear': str(endyear),
            'catalog': True,
            'calculations': False,
            'annualaverage': True,
            'aspects': False,
            'registrationkey': os.getenv('BLS_REGISTRATION_KEY')
        })
        response = requests.post(URL, data=data, headers={'Content-type': 'application/json'})
        if response.next:
            raise Exception('Response contains next! Be sure to accomodate this!')
        out += json.loads(response.text)['Results']['series']
    return out
