"""Versioned replacement syllabus. Each Python lesson has exactly one original Java time slot.

Keep these stable keys for saved-plan upgrades. Never transfer a completion between languages.
"""
PY_DOC = "https://docs.python.org/3/"
DJ_DOC = "https://docs.djangoproject.com/en/5.2/"
DRF = "https://www.django-rest-framework.org/"
PYTHON_TRACK = dict(slug="python", name="Python & Django", short_name="Python", icon="terminal", color="#437452",
                    description="Python fluency, Django ORM, REST APIs, testing and a local backend project.")

# Old topic -> (stable key, display title, direct reference, ordered replacement lessons).
SLOTS = {
    "java-fundamentals": ("python-basics", "Python Fundamentals & Objects", PY_DOC + "tutorial/classes.html", [
        "Trace Python name binding, mutable objects, and identity vs equality", "Model an interview session with a dataclass and instance methods",
        "Explain hashing, equality and what can be a dictionary key", "Test a class with shared versus per-instance state"]),
    "java-collections": ("python-collections", "Python Collections", PY_DOC + "library/collections.html", [
        "Choose between list, tuple, set and dict using operation costs", "Group anagrams with defaultdict and count events with Counter",
        "Use deque and heapq for queue and priority operations", "Implement a bounded LRU cache using OrderedDict"]),
    "java-generics-streams": ("python-iteration", "Iterators, Generators & Type Hints", PY_DOC + "howto/functional.html", [
        "Trace iter(), next() and StopIteration", "Build a lazy generator over study sessions and measure memory use",
        "Compose a generator pipeline with filtering and aggregation", "Type an Iterable input and test it with a one-shot generator"]),
    "java-exceptions-strings": ("python-errors", "Python Exceptions & Context Managers", PY_DOC + "tutorial/errors.html", [
        "Catch specific exceptions and preserve the original cause", "Parse structured text with immutable strings and join",
        "Implement a context manager that always releases its resource", "Test malformed input and cleanup on early exit"]),
    "java-concurrency-1": ("python-concurrency", "Python Threads & Synchronization", PY_DOC + "library/threading.html", [
        "Compare threads and processes for I/O-bound and CPU-bound work", "Protect a shared read-modify-write operation with a lock",
        "Build a producer-consumer queue with a clean shutdown", "Explain deadlock conditions in a two-lock program"]),
    "java-concurrency-2": ("python-async", "Async Python & Executors", PY_DOC + "library/asyncio-task.html", [
        "Schedule independent coroutines and inspect results", "Limit concurrent I/O with asyncio.Semaphore",
        "Handle cancellation and timeouts without swallowing errors", "Compare an async pipeline with ThreadPoolExecutor on the same workload"]),
    "jvm-gc": ("python-runtime", "Python Memory & Profiling", PY_DOC + "library/tracemalloc.html", [
        "Trace reference counts, cycles and garbage collection in CPython", "Use tracemalloc snapshots to locate retained allocations",
        "Profile a slow function before choosing an optimization"]),
    "java-revision-1": ("python-revision", "Python Interview Revision", PY_DOC + "tutorial/datastructures.html", [
        "Rebuild a frequency counter and iterator without notes", "Explain mutable defaults, shallow copies and late binding", "Run a timed Python collections mock and review mistakes"]),
    "spring-core": ("django-core", "Django Requests, Views & URLs", DJ_DOC + "intro/tutorial01/", [
        "Trace a request from the URL resolver to a Django view", "Build a local project and its first app",
        "Compare function and class-based views", "Write a request test for a named URL and JSON response"]),
    "spring-boot-rest": ("django-rest", "Django REST APIs & Serializers", DRF + "tutorial/1-serialization/", [
        "Validate incoming API data with a DRF serializer", "Choose status codes and separate read and write representations", "Build a CRUD API for interview practice sessions"]),
    "spring-data-jpa": ("django-orm", "Django Models, QuerySets & Transactions", DJ_DOC + "topics/db/optimization/", [
        "Model topics and sessions with foreign keys and migrations", "Remove N+1 queries using select_related and prefetch_related", "Make a multi-row update atomic and test rollback"]),
    "spring-security": ("django-auth", "Django Validation & Permissions", DRF + "api-guide/permissions/", [
        "Compare Django authentication with object-level authorization", "Validate ownership and reject invalid serializer input", "Test that one learner cannot edit another learner’s record"]),
    "spring-testing-docker": ("django-testing", "Testing Django Applications", DJ_DOC + "topics/testing/overview/", [
        "Write model and API tests using an isolated test database", "Assert query counts and cover boundary cases", "Package and test a Django service locally"]),
    "spring-project": ("django-project", "Django Project: Interview Tracker", DJ_DOC + "topics/db/models/", [
        "Design the data model and API contract for an interview tracker", "Implement filtering, pagination and transactional writes", "Document setup and run the project’s regression suite"]),
    "java-spring-revision": ("django-revision", "Python & Django Interview Revision", DJ_DOC + "topics/", [
        "Trace an ORM query, transaction and request from memory", "Mock interview: explain middleware, serializers and query optimization"]),
    "microservices": ("django-services", "Django Service Boundaries", DJ_DOC + "topics/db/transactions/", [
        "Split a Django monolith on domain boundaries and define its contracts", "Design idempotent updates and recover from partial service failure"]),
}
CROSSOVER = {
    "Why patterns? + thread-safe Singleton (enum, double-checked locking)": "Compare module-level instances with injected dependencies in Python",
    "Spot patterns in the JDK & Spring (Iterator, BeanFactory, proxies)": "Identify iterators, middleware chains and strategies in Python and Django",
    "Run local LLMs for free with Ollama; call them from Java or Python": "Call a local Ollama model from Python and inspect the response",
    "Build: an LLM-powered CLI or Spring AI endpoint": "Build a Python CLI that explains an interview concept with local Ollama",
    "Resume v2: add your Spring Boot service and RAG/agent projects": "Update your resume with the Django service and local AI project",
    "Rapid fire: Java & Spring Boot": "Rapid fire: Python, Django and DRF",
}


def replacement(old):
    slug, name, url, titles = SLOTS[old["slug"]]
    ref = {"title": name + " · reference", "url": url, "site": "Official documentation"}
    return {**old, "slug": slug, "name": name, "summary": ". ".join(titles[:2]) + ".", "track": "python",
            "resources": [ref], "practice": [], "tasks": [(kind, title, minutes, priority, [ref])
                for (kind, _, minutes, priority, _), title in zip(old["tasks"], titles, strict=True)]}

# Standalone question data stays reproducible for the v2 saved-plan upgrade.
# Prompt | correct | distractor | distractor | explanation.
CHECKS = {
    "python-basics": [
        ("Which dictionary key is valid?", "A tuple of integers", "A list of integers", "A set of integers", "Dictionary keys must have stable hashes; a tuple of hashable members qualifies."),
        ("When two names refer to one list, what does append do?", "Both names see the new element", "It makes an independent list", "It rebinds both names", "append mutates the list; assignment does not copy an object."),
        ("When is a function's default list argument created?", "When the definition executes", "On each call", "When the caller returns", "Use None and construct a list inside the function to avoid shared mutable defaults.")],
    "python-collections": [("Which container provides efficient pops from both ends?", "deque", "tuple", "list", "A deque avoids the shifts required to remove the first list element."), ("What does Counter return for a missing key?", "Zero", "None", "KeyError", "It models a multiset: an absent item has count zero.")],
    "python-iteration": [("What does yield preserve between calls?", "The generator’s suspended frame", "Every element produced so far", "A separate worker thread", "Execution resumes after yield with local variables intact."), ("What happens when a generator runs out of items?", "next() raises StopIteration", "next() returns None", "Iteration restarts", "A for loop consumes StopIteration internally; iterators are not automatically rewindable.")],
    "python-errors": [("Which method runs when leaving a with block?", "__exit__", "__iter__", "__del__ only", "The context manager receives exception information and can release resources even on error.")],
    "python-concurrency": [("What protects a compound update shared by threads?", "A lock around the entire update", "Two independent reads", "The variable name", "Mutual exclusion must cover both read and write.")],
    "python-async": [("Why does blocking I/O hurt an event loop?", "Other tasks cannot run on that loop thread", "It creates a new process", "Coroutines lose their state", "Await nonblocking I/O or send a blocking call to a worker thread.")],
    "python-runtime": [("What do two tracemalloc snapshots help compare?", "Changes in traced allocations", "Only CPU clock speed", "Database locks", "Group differences by line or traceback to locate retained Python allocations.")],
    "python-revision": [("Does a shallow copy duplicate nested lists?", "No, it shares nested objects", "Yes, always", "Only for tuples", "The outer container is new; references to its contents are reused.")],
    "django-core": [("What maps a path to a Django view?", "URLconf", "A template block", "A model manager", "Django tests URL patterns in order and invokes the first matching view.")],
    "django-rest": [("Where should a DRF serializer reject conflicting input fields?", "validate()", "to_representation()", "get_queryset()", "Object-level validation runs after individual fields have been validated.")],
    "django-orm": [("Which method can join a single-valued foreign key in one query?", "select_related", "iterator only", "bulk_update", "select_related joins the related table; prefetch_related performs separate batch queries.")],
    "django-auth": [("Does authenticating a caller grant access to every row?", "No, verify permissions and scope the queryset", "Yes, for any session", "Only on GET requests", "Identity is distinct from authorization to a particular object.")],
    "django-testing": [("Which assertion spots an N+1 regression?", "assertNumQueries", "assertTemplateUsed alone", "assertRaises alone", "Measure queries while actually evaluating the queryset or rendering the response.")],
    "django-project": [("Where should a uniqueness rule survive concurrent writes?", "A database constraint", "Only client-side validation", "Only a pre-save lookup", "Two clients can pass a lookup simultaneously; the database enforces the invariant.")],
    "django-revision": [("When does list(queryset) normally run its SQL?", "When the unevaluated queryset is consumed", "When its model is declared", "Only after a write", "QuerySets are lazy until evaluated.")],
    "django-services": [("Why use transaction.on_commit for a post-write notification?", "To avoid notifying about a rolled-back change", "To encrypt the payload", "To remove all delivery failures", "The callback runs only after commit; durable delivery needs additional guarantees.")],
}


def quiz_items(slug):
    for i, (prompt, correct, alt1, alt2, why) in enumerate(CHECKS[slug]):
        choices = [alt1, alt2]
        pos = (i + len(slug)) % 3
        choices.insert(pos, correct)
        yield prompt, choices, pos, why
