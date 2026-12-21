from django.db import models

class TicTacToeResult(models.Model):
    difficulty_level = models.CharField(max_length=12)
    winner = models.CharField(max_length=3)
    created_at = models.DateTimeField(auto_now_add=True)

class MedianEarningsByAge(models.Model):
    """dbt mart: dbt/models/marts/median_earnings_by_age.sql"""

    id = models.BigIntegerField(primary_key=True)
    year = models.IntegerField()
    age_group = models.TextField()
    age_min = models.IntegerField()
    age_max = models.IntegerField(null=True)
    yearly_earnings_constant_dollars = models.FloatField()
    constant_dollars_year = models.IntegerField()

    class Meta:
        managed = False
        db_table = 'median_earnings_by_age'

class MedianEarningsByBirthCohort(models.Model):
    """dbt mart: dbt/models/marts/median_earnings_by_birth_cohort.sql"""

    id = models.BigIntegerField(primary_key=True)
    birth_decade = models.IntegerField()
    age_group = models.TextField()
    age_min = models.IntegerField()
    year = models.IntegerField()
    yearly_earnings_constant_dollars = models.FloatField()
    constant_dollars_year = models.IntegerField()

    class Meta:
        managed = False
        db_table = 'median_earnings_by_birth_cohort'
