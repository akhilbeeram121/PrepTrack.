"""Per-learner rate limits for endpoints that call paid or slow outside services."""
from rest_framework.throttling import UserRateThrottle


class TutorThrottle(UserRateThrottle):
    scope = "tutor"


class BillingThrottle(UserRateThrottle):
    scope = "billing"


class OnboardingThrottle(UserRateThrottle):
    scope = "onboarding"
