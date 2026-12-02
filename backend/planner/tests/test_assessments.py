from datetime import date, timedelta

from django.test import TestCase

from planner.tests.base import ScopedTestCase

from planner.models import AssessmentAttempt, Question, Task
from planner.services import assessments, planning, scheduler

START = date(2026, 1, 5)


class AssessmentTestCase(ScopedTestCase):
    def setUp(self):
        self.settings = planning.build_plan(START)
        scheduler.sync(START, force=True)

    def test_quiz_uses_topics_from_its_week(self):
        quiz = assessments.generate(self.settings, 1)
        self.assertEqual(len(quiz.question_ids), assessments.QUIZ_SIZE)
        weeks = set(Question.objects.filter(id__in=quiz.question_ids).values_list("topic__week", flat=True))
        self.assertEqual(weeks, {1})

    def test_regenerate_changes_the_question_set(self):
        first = assessments.generate(self.settings, 2).question_ids
        second = assessments.generate(self.settings, 2).question_ids
        self.assertNotEqual(first, second)

    def test_late_weeks_fall_back_to_earlier_topics(self):
        quiz = assessments.generate(self.settings, 26)
        self.assertEqual(len(quiz.question_ids), assessments.QUIZ_SIZE)

    def test_locked_week_cannot_be_submitted(self):
        with self.assertRaises(scheduler.SchedulerError):
            assessments.submit(self.settings, 5, {}, duration_seconds=0, today=START)

    def test_wrong_answers_create_weak_topics_and_revision_tasks(self):
        quiz = assessments.get_or_generate(self.settings, 1)
        questions = Question.objects.filter(id__in=quiz.question_ids)
        wrong = {str(q.id): (q.answer_index + 1) % len(q.options) for q in questions}
        day = START + timedelta(days=6)
        scheduler.sync(day)
        attempt = assessments.submit(self.settings, 1, wrong, duration_seconds=900, today=day)
        self.assertEqual(attempt.correct_count, 0)
        self.assertTrue(attempt.weak_topic_ids)
        revision = Task.objects.filter(source_attempt=attempt)
        self.assertTrue(revision.exists())
        for task in revision:
            self.assertIsNotNone(task.scheduled_date)
        assessment_task = Task.objects.get(kind=Task.Kind.ASSESSMENT, assessment_week=1)
        self.assertEqual(assessment_task.status, Task.Status.COMPLETED)
        # A retake doesn't duplicate pending revision tasks for the same topic.
        assessments.submit(self.settings, 1, wrong, duration_seconds=600, today=day)
        self.assertEqual(Task.objects.filter(source_attempt__isnull=False).count(), revision.count())
        self.assertEqual(AssessmentAttempt.objects.count(), 2)

    def test_perfect_score_has_no_weak_topics(self):
        quiz = assessments.get_or_generate(self.settings, 1)
        right = {str(q.id): q.answer_index for q in Question.objects.filter(id__in=quiz.question_ids)}
        attempt = assessments.submit(self.settings, 1, right, duration_seconds=600, today=START)
        self.assertEqual(attempt.score_percent, 100.0)
        self.assertEqual(attempt.weak_topic_ids, [])

    def test_every_bank_question_is_well_formed(self):
        for question in Question.objects.all():
            self.assertGreaterEqual(len(question.options), 2)
            self.assertLess(question.answer_index, len(question.options))
            self.assertEqual(len(set(question.options)), len(question.options), question.prompt)
