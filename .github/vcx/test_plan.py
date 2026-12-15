import datetime as dt
import unittest
from plan import plan
from refresh import NY


def utc(stamp):
    return dt.datetime.fromisoformat(stamp + '+00:00').astimezone(NY)


class TestPlan(unittest.TestCase):
    def test_missed_primary_and_duplicate(self):
        now = utc('2026-12-15T02:41')
        day = '2026-12-14'
        for state in [{'session':'2026-12-11', 'completed':'2026-12-11'},
                      {'session':day}, {'session':day, 'completed':'2026-12-11'}]:
            self.assertEqual(plan(now, state), ('refresh', day))
        done = {'session':day, 'completed':day}
        self.assertEqual(plan(now, done), ('verify', day))
        self.assertEqual(plan(now, done, force=True), ('refresh', day))
        with self.assertRaises(ValueError):
            plan(now, {'session':'2026-12-15'})

    def test_evening_midnight_and_morning_in_both_seasons(self):
        for day in ['2026-12-18','2027-03-15','2027-07-09','2027-11-08']:
            close = dt.datetime.fromisoformat(day+'T17:37').replace(tzinfo=NY)
            tomorrow = str(close.date()+dt.timedelta(days=1))
            for instant in [close, close.replace(hour=20,minute=17),
                            utc(tomorrow+'T02:41'),utc(tomorrow+'T05:44'),
                            utc(tomorrow+'T12:23')]:
                self.assertEqual(plan(instant, {'session':'2026-12-11'}), ('refresh',day))

    def test_holiday_and_early_close(self):
        state = {'session':'2026-12-23'}
        self.assertEqual(plan(utc('2026-12-25T12:23'), state), ('refresh','2026-12-24'))
        for stamp in ['2026-12-25T22:37','2026-12-26T02:41','2026-12-26T12:23']:
            self.assertEqual(plan(utc(stamp), state), ('holiday',''))
            self.assertEqual(plan(utc(stamp), state, force=True), ('refresh','2026-12-24'))
