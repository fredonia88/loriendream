import json
from datetime import date
from unittest.mock import patch

import pytest
from django.core import mail
from django.test import Client
from pytest_django.fixtures import Settings
from web.blog import Post
from web.models import MedianEarningsByAge, MedianEarningsByBirthCohort, TicTacToeResult

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize('path', ['/', '/about', '/contact', '/bls/', '/bls/housing-data', '/bls/childcare-data', '/tictactoe/', '/blog/'])
def test_pages(client: Client, path: str) -> None:
    assert client.get(path).status_code == 200


def test_404(client: Client) -> None:
    assert client.get('/nope').status_code == 404


def test_blog_post(client: Client) -> None:
    post = Post('hello', 'Hello', date(2026, 1, 1), '', '<p>hi</p>')
    with patch('web.views.load_posts', return_value=(post,)), patch('web.views.get_post', side_effect=lambda s: post if s == 'hello' else None):
        assert 'Hello' in client.get('/blog/').content.decode()
        assert client.get('/blog/hello/').status_code == 200
        assert client.get('/blog/nope/').status_code == 404


def test_bls_endpoints(client: Client) -> None:
    for i, (year, earnings) in enumerate([(1979, 30000.0), (2025, 33000.0)], 1):
        MedianEarningsByAge.objects.create(id=i, year=year, age_group='16 to 24', age_min=16, age_max=24,
                                           yearly_earnings_constant_dollars=earnings, constant_dollars_year=2025)
    for i, (decade, group, age_min, year) in enumerate([(1960, '25 to 34', 25, 1994), (1960, '16 to 24', 16, 1984)], 1):
        MedianEarningsByBirthCohort.objects.create(id=i, birth_decade=decade, age_group=group, age_min=age_min, year=year,
                                                   yearly_earnings_constant_dollars=1.0, constant_dollars_year=2025)

    chart = client.get('/bls/chart-data').json()
    assert chart[0]['label'] == '16 to 24'
    assert [p['x'] for p in chart[0]['data']] == ['1979', '2025']

    cohorts = client.get('/bls/cohort-data').json()
    assert cohorts['labels'] == ['16 to 24', '25 to 34']
    assert [p['year'] for p in cohorts['datasets'][0]['data']] == [1984, 1994]


@patch('django_recaptcha.fields.ReCaptchaField.validate', return_value=None)
def test_contact_sends_email(_: object, client: Client, settings: Settings) -> None:
    settings.EMAIL_RECIPIENT = 'me@example.com'
    resp = client.post('/contact', {'name': 'Ann', 'email': 'ann@example.com', 'message': 'hi', 'g-recaptcha-response': 'x'})
    assert resp.status_code == 302
    assert len(mail.outbox) == 1
    assert 'ann@example.com' in mail.outbox[0].body


@patch('django_recaptcha.fields.ReCaptchaField.validate', return_value=None)
def test_contact_invalid_form_rerenders(_: object, client: Client) -> None:
    resp = client.post('/contact', {'name': 'Ann', 'email': 'not-an-email', 'message': 'hi', 'g-recaptcha-response': 'x'})
    assert resp.status_code == 200
    assert not mail.outbox


def test_contact_missing_captcha_rerenders(client: Client) -> None:
    resp = client.post('/contact', {'name': 'Ann', 'email': 'ann@example.com', 'message': 'hi'})
    assert resp.status_code == 200
    assert resp.context['captcha_error'] is True
    assert not mail.outbox


def _move(client: Client, body: object) -> dict:
    return client.post('/tictactoe/board', json.dumps(body), content_type='application/json').json()


def test_tictactoe_game_records_result(client: Client) -> None:
    board = client.get('/tictactoe/board', headers={'Difficulty-Level': 'Unbeatable'}).json()['board']
    assert board == [[''] * 3] * 3

    data = {'winner': None}
    while not data['winner']:
        free = [(r, c) for r in range(3) for c in range(3) if (data.get('board') or board)[r][c] == '']
        data = _move(client, {'row': free[0][0], 'col': free[0][1]})
        if not data['winner']:
            data = _move(client, 'compMove')

    assert data['winner'] in ('O', 'Tie')
    assert TicTacToeResult.objects.get().difficulty_level == 'Unbeatable'

    stats = client.get('/tictactoe/', {'difficulty': 'Unbeatable'}, headers={'x-requested-with': 'XMLHttpRequest'}).json()
    assert stats['games_played'] == 1


def test_tictactoe_taken_square(client: Client) -> None:
    client.get('/tictactoe/board', headers={'Difficulty-Level': 'Easy'})
    _move(client, {'row': 0, 'col': 0})
    resp = client.post('/tictactoe/board', json.dumps({'row': 0, 'col': 0}), content_type='application/json')
    assert resp.status_code == 400
