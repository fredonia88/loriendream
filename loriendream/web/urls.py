from django.urls import path
from .views import (
    HomeView, 
    ContactView,
    AboutView,
    BlogView,
    BlogPostView,
    TicTacToeView,
    TicTacToeBoardView,
    ErcotView,
    BlsView,
    BlsChartView,
    BlsCohortChartView,
    BlsHousingChartView,
    BlsChildcareChartView
)

urlpatterns = [
    path('', HomeView.as_view(), name='home'),
    path('contact', ContactView.as_view(), name='contact'),
    path('about', AboutView.as_view(), name='about'),
    path('blog/', BlogView.as_view(), name='blog'),
    path('blog/<slug:slug>/', BlogPostView.as_view(), name='blog_post'),
    path('tictactoe/', TicTacToeView.as_view(), name='tictactoe'),
    path('tictactoe/board', TicTacToeBoardView.as_view(), name='tictactoe_board'),
    #path('ercot', ErcotView.as_view(), name='ercot'),
    path('bls/', BlsView.as_view(), name='bls'),
    path('bls/chart-data', BlsChartView.as_view(), name='bls_chart_data'),
    path('bls/cohort-data', BlsCohortChartView.as_view(), name='bls_cohort_data'),
    path('bls/housing-data', BlsHousingChartView.as_view(), name='bls_housing_data'),
    path('bls/childcare-data', BlsChildcareChartView.as_view(), name='bls_childcare_data'),
]