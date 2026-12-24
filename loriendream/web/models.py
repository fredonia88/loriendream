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

class HousingAffordabilityByBirthCohort(models.Model):
    """dbt mart: dbt/models/marts/housing_affordability_by_birth_cohort.sql"""

    id = models.IntegerField(primary_key=True)
    birth_decade = models.IntegerField()
    year = models.IntegerField()
    median_home_price = models.FloatField()
    mortgage_rate = models.FloatField()
    annual_payment = models.FloatField()
    annual_earnings = models.FloatField()
    payment_share_pct = models.FloatField()

    class Meta:
        managed = False
        db_table = 'housing_affordability_by_birth_cohort'

class ChildcareVsEarningsByYear(models.Model):
    """dbt mart: dbt/models/marts/childcare_vs_earnings_by_year.sql"""

    id = models.IntegerField(primary_key=True)
    year = models.IntegerField()
    childcare_index = models.FloatField()
    all_items_index = models.FloatField()
    earnings_25_34_index = models.FloatField()

    class Meta:
        managed = False
        db_table = 'childcare_vs_earnings_by_year'
