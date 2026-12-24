"""Engine-only tests. Run from the repo root with python -m unittest backend.api.test_planner."""
from itertools import combinations
import unittest

from .engine import CATALOG, assess


def plan(*skills, **options):
    return assess([], {name: .7 for name in skills}, **options)['plan']


class BudgetTests(unittest.TestCase):
    def test_budget_includes_validation_and_does_not_offer_invalid_actions(self):
        result = plan('Python', 'Git', budget=8)
        self.assertFalse(result['feasible'])
        self.assertEqual(result['actions'], [])
        self.assertIsNone(result['total_hours'])
        self.assertEqual(result['minimum_hours'], 8.5)
        self.assertEqual(result['shortfall_hours'], .5)
        self.assertEqual([item['total_hours'] for item in result['alternatives']], [12.5, 8.5])
        self.assertFalse(any(item['fits_budget'] for item in result['alternatives']))

    def test_equal_budget_and_objective(self):
        for limit, objective, expected in [(8.5, 'actions', 8.5), (12.5, 'actions', 12.5),
                                            (None, 'hours', 8.5), (None, 'actions', 12.5)]:
            result = plan('Python', 'Git', budget=limit, objective=objective)
            self.assertEqual(result['total_hours'], expected)
            self.assertEqual(result['shortfall_hours'], 0)
            self.assertEqual(result['validation_hours'], .5)

    def test_validation_only_and_ready(self):
        evidence = [dict(skill='Python', value=1, kind='declaration',
                         observed_at='2026-01-01T00:00:00Z')]
        from datetime import datetime, timezone
        now = datetime(2026, 1, 1, tzinfo=timezone.utc)
        def report():
            return assess(evidence, {'Python': .6}, budget=.25, now=now)['plan']
        self.assertEqual(report()['minimum_hours'], .25)
        self.assertEqual(report()['actions'][0]['kind'], 'validation')
        evidence[0]['kind'] = 'assessment'
        self.assertEqual(report()['minimum_hours'], 0)
        self.assertEqual(report()['actions'], [])

    def test_frontier_against_enumeration_with_overlapping_projects(self):
        skills = {'Python', 'SQL', 'Git', 'Pandas', 'NumPy'}
        activities = [({skill}, CATALOG['skills'][skill]['hours']) for skill in skills]
        activities += [({'Python', 'SQL', 'Git'}, 12), ({'Python', 'Pandas', 'NumPy'}, 14)]
        covers = {(n, sum(cost for _, cost in group) + .25 * len(skills))
                  for n in range(1, len(activities) + 1)
                  for group in combinations(activities, n)
                  if set.union(*(names for names, _ in group)) == skills}
        frontier = sorted((n, h) for n, h in covers
                          if not any(m <= n and t <= h and (m, t) != (n, h) for m, t in covers))
        choices = plan(*skills)['alternatives']
        self.assertEqual([(c['learning_count'], c['total_hours']) for c in choices], frontier)
        for choice in choices:
            selected = plan(*skills, budget=choice['total_hours'])
            self.assertEqual(len(selected['actions']), choice['learning_count'])
            self.assertEqual(selected['total_hours'], choice['total_hours'])
