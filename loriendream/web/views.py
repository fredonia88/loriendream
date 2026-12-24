import json
from .models import (
    TicTacToeResult,
    MedianEarningsByAge,
    MedianEarningsByBirthCohort,
    HousingAffordabilityByBirthCohort,
    ChildcareVsEarningsByYear
)
from .forms import ContactForm
from .tic_tac_toe import TicTacToe, MoveIsTaken
from .blog import load_posts, get_post
from django.views import View
from django.shortcuts import render, redirect
from django.core.mail import send_mail
from django.conf import settings
from django.http import JsonResponse, Http404, HttpRequest, HttpResponse
from django.contrib import messages

class HomeView(View):
    template_name = 'home.html'

    def get(self, request):

        return render(request, self.template_name)

class ContactView(View):
    template_name = 'contact.html'
    form = ContactForm

    def get(self, request):
        context = {
            'title': 'Contact',
            'form': self.form
        }

        return render(request, self.template_name, context)
    
    def post(self, request):
        submission = self.form(request.POST)
        if submission.is_valid():
            name = submission.cleaned_data['name']
            email = submission.cleaned_data['email']
            message = submission.cleaned_data['message']

            send_mail(
                subject=f'New Portfolio Email From {name}!',
                message=f'Email: {email}\nMessage: {message}',
                from_email=settings.EMAIL_HOST_USER,
                recipient_list=[f'{settings.EMAIL_RECIPIENT}'],
                fail_silently=False,
            )
            messages.success(request, '- email sent!')

            return redirect('contact')
        
        context = {'title': 'Contact', 'form': submission}
        if 'captcha' in submission.errors.as_data():
            del submission.errors['captcha']
            context['captcha_error'] = True

        return render(request, self.template_name, context)

class AboutView(View):
    template_name = 'about.html'

    def get(self, request):
        context = {
            'title': 'About'
        }

        return render(request, self.template_name, context)

class BlogView(View):
    template_name = 'blog.html'

    def get(self, request: HttpRequest) -> HttpResponse:

        return render(request, self.template_name, {'title': 'Blog', 'posts': load_posts()})

class BlogPostView(View):
    template_name = 'blog_post.html'

    def get(self, request: HttpRequest, slug: str) -> HttpResponse:
        post = get_post(slug)
        if not post:
            raise Http404

        return render(request, self.template_name, {'title': post.title, 'post': post})

class ErcotView(View):
    template_name = 'ercot.html'

    def get(self, request):
        context = {
            'title': 'Ercot'
        }

        return render(request, self.template_name, context)

def cohort_pivot() -> tuple[list[str], list[tuple[int, list[tuple[float, int] | None]]]]:
    """Birth decade x age group -> (earnings, year), for the table view."""

    rows = MedianEarningsByBirthCohort.objects.order_by('birth_decade', 'age_min').values()
    groups = [g for _, g in sorted({(r['age_min'], r['age_group']) for r in rows})]
    cells = {}
    for r in rows:
        cells.setdefault(r['birth_decade'], {})[r['age_group']] = (r['yearly_earnings_constant_dollars'], r['year'])

    return groups, [(d, [c.get(g) for g in groups]) for d, c in cells.items()]


class BlsView(View):
    template_name = 'bls.html'

    def get(self, request: HttpRequest) -> HttpResponse:
        groups, rows = cohort_pivot()
        housing = HousingAffordabilityByBirthCohort.objects.order_by('birth_decade')

        return render(request, self.template_name, {'title': 'Bls', 'cohort_groups': groups, 'cohort_rows': rows, 'housing': housing})


class BlsChartView(View):
    model = MedianEarningsByAge

    def get(self, request: HttpRequest) -> JsonResponse:

        datasets = {}
        rows = self.model.objects.order_by('age_min', 'year').values('year', 'age_group', 'yearly_earnings_constant_dollars')
        for r in rows:
            ds = datasets.setdefault(r['age_group'], {'label': r['age_group'], 'data': [], 'fill': False, 'tension': 0.1})
            ds['data'].append({'x': str(r['year']), 'y': r['yearly_earnings_constant_dollars']})

        return JsonResponse(list(datasets.values()), safe=False)


class BlsCohortChartView(View):
    model = MedianEarningsByBirthCohort

    def get(self, request: HttpRequest) -> JsonResponse:
        """x = age groups; one dataset per birth decade, points carry the survey year."""

        rows = list(self.model.objects.order_by('birth_decade', 'age_min').values())
        labels = [g for _, g in sorted({(r['age_min'], r['age_group']) for r in rows})]
        datasets = {}
        for r in rows:
            ds = datasets.setdefault(r['birth_decade'], {'label': f"Born {r['birth_decade']}s", 'data': []})
            ds['data'].append({'x': r['age_group'], 'y': r['yearly_earnings_constant_dollars'], 'year': r['year']})

        return JsonResponse({'labels': labels, 'datasets': list(datasets.values())})


class BlsHousingChartView(View):

    def get(self, request: HttpRequest) -> JsonResponse:

        return JsonResponse(list(HousingAffordabilityByBirthCohort.objects.order_by('birth_decade').values()), safe=False)


class BlsChildcareChartView(View):

    def get(self, request: HttpRequest) -> JsonResponse:

        return JsonResponse(list(ChildcareVsEarningsByYear.objects.order_by('year').values()), safe=False)


class TicTacToeView(View):
    template_name = 'tictactoe.html'
    model = TicTacToeResult

    def get(self, request):
        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return self.get_stats(request)

        context = {
            'title': 'Tic Tac Toe'
        }

        return render(request, self.template_name, context)

    def get_stats(self, request):

        difficulty_level = request.GET.get('difficulty', 'All')
        if difficulty_level == 'All':
            result = self.model.objects.all()
        else:
            result = self.model.objects.filter(difficulty_level=difficulty_level)

        games_played = result.count()
        user_wins = result.filter(winner='X').count()
        comp_wins = result.filter(winner='O').count()
        ties = result.filter(winner='Tie').count()

        if games_played > 0:
            user_win_rate = round((user_wins / games_played) * 100, 1)
            comp_win_rate = round((comp_wins / games_played) * 100, 1)
            tie_rate = round((ties / games_played) * 100, 1)
        else:
            user_win_rate = comp_win_rate = tie_rate = 0.0

        stats = {
            'difficulty_level': difficulty_level,
            'games_played': games_played,
            'user_wins': user_wins,
            'comp_wins': comp_wins,
            'ties': ties,
            'user_win_rate': user_win_rate,
            'comp_win_rate': comp_win_rate,
            'tie_rate': tie_rate
        }

        return JsonResponse(stats)

class TicTacToeBoardView(View):
    template_name = 'tictactoe.html'

    def get(self, request):
        level = request.headers['Difficulty-Level']
        game = TicTacToe(difficulty_level=level)
        request.session['board'] = game.board
        request.session['difficulty-level'] = game.difficulty_level

        return JsonResponse({'board': game.board})
    
    def post(self, request):
        try:
            board = request.session.get('board')
            level = request.session.get('difficulty-level')
            game = TicTacToe(board=board, difficulty_level=level)

            body = json.loads(request.body)
            if body == 'compMove':
                game.comp_move()
            else:
                row = int(body['row'])
                col = int(body['col'])
                game.user_move(row, col)

            winner = game.victory_for(game.board)
            if winner: 
                TicTacToeResult.objects.create(
                    winner = winner,
                    difficulty_level = level
                )

            request.session['board'] = game.board
            return JsonResponse({'board': game.board, 'winner': winner, 'difficulty_level': game.difficulty_level})
        except MoveIsTaken as e:
            response = {'error': str(e)}
            return JsonResponse(response, status=400)
        