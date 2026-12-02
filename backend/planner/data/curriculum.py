"""The six-month (26-week) FAANG SDE preparation curriculum.

Every link points to a free resource. Task minutes are realistic estimates and each
week's study days stay under the 180-minute daily limit.
"""

from __future__ import annotations

from .java_path import lesson_ref
from .python_path_v1 import CROSSOVER, PYTHON_TRACK, SLOTS, replacement
from .topic_reading import reading

TRACKS = [
    {
        "slug": "dsa",
        "name": "DSA & Problem Solving",
        "short_name": "DSA",
        "color": "#C2693E",
        "icon": "braces",
        "description": "Pattern-wise data structures & algorithms with curated LeetCode sets.",
    },
    {
        "slug": "core",
        "name": "CS Fundamentals",
        "short_name": "CS Core",
        "color": "#5A7BA6",
        "icon": "cpu",
        "description": "OOPS, DBMS, Operating Systems and Computer Networks.",
    },
    {
        "slug": "java",
        "name": "Java & Spring Boot",
        "short_name": "Java",
        "color": "#5E8C61",
        "icon": "coffee",
        "description": "Core Java, concurrency, JVM, Spring Boot and backend development.",
    },
    {
        "slug": "design",
        "name": "LLD, HLD & Design Patterns",
        "short_name": "Design",
        "color": "#8A6FB0",
        "icon": "layers",
        "description": "Design patterns, low-level design and high-level system design.",
    },
    {
        "slug": "ai",
        "name": "AI, LLMs, RAG & Agents",
        "short_name": "AI",
        "color": "#B98A1E",
        "icon": "sparkles",
        "description": "ML foundations, transformers, LLM apps, RAG and AI agents.",
    },
    {
        "slug": "interview",
        "name": "Interview Preparation",
        "short_name": "Interview",
        "color": "#B0577A",
        "icon": "mic",
        "description": "Resume, behavioral stories, mock interviews and company-wise prep.",
    },
]

MONTHS = {
    1: ("Foundations", "Arrays to stacks, the pillars of OOP, core Java and SQL."),
    2: ("Core Patterns & Databases", "Binary search to heaps, DBMS internals, Java concurrency and OS basics."),
    3: ("Trees, Graphs & Systems", "Trees and graphs, operating systems, networking and Spring Boot."),
    4: ("Dynamic Programming & Design Patterns", "DP mastery, GoF design patterns, a Spring Boot project and LLD."),
    5: ("System Design & AI Foundations", "LLD and HLD case studies, advanced DSA, ML, transformers and RAG."),
    6: ("AI Agents & Interview Mastery", "AI agents, behavioral prep, mock loops and company-wise revision."),
}

WEEK_THEMES = {
    1: "Arrays, hashing & the four pillars of OOP",
    2: "Two pointers, prefix sums, collections & SOLID",
    3: "Sliding window, streams & relational databases",
    4: "Stacks, advanced SQL & modern Java",
    5: "Binary search, normalization & threads",
    6: "Linked lists, transactions & executors",
    7: "Backtracking, NoSQL, JVM & your resume",
    8: "Heaps, processes & CPU scheduling",
    9: "Binary trees, synchronization & Spring Core",
    10: "BSTs, tries, virtual memory & REST APIs",
    11: "Graph traversal, file systems & JPA",
    12: "Union-Find, shortest paths, TCP/IP & security",
    13: "Intervals, greedy, HTTP/DNS/TLS & testing",
    14: "1-D DP, creational patterns & your Spring project",
    15: "2-D DP, structural patterns & STAR stories",
    16: "Hard DP & behavioral design patterns",
    17: "Bits & math, LLD fundamentals & microservices",
    18: "Advanced graphs & LLD case studies",
    19: "Segment trees, HLD fundamentals & ML basics",
    20: "Blind 75 sweep, databases at scale & transformers",
    21: "Company-tagged practice, messaging & prompt engineering",
    22: "Hard problems, HLD case studies & RAG",
    23: "DSA mock rounds, HLD case studies & advanced RAG",
    24: "AI agents, revision sprint & mock interviews",
    25: "Multi-agent systems & company-wise preparation",
    26: "Final revision & full mock loops",
}


def month_of_week(week: int) -> int:
    if week <= 4:
        return 1
    if week <= 8:
        return 2
    if week <= 13:
        return 3
    if week <= 17:
        return 4
    if week <= 22:
        return 5
    return 6


def lc(slug: str, title: str, difficulty: str) -> dict:
    return {
        "title": title,
        "url": f"https://leetcode.com/problems/{slug}/",
        "site": "LeetCode",
        "difficulty": difficulty,
    }


def link(title: str, url: str, site: str = "") -> dict:
    return {"title": title, "url": url, "site": site}


def lc_tag(tag: str, label: str) -> dict:
    return link(f"LeetCode · {label} problems", f"https://leetcode.com/problem-list/{tag}/", "LeetCode")


NEETCODE = link("NeetCode roadmap (free video explanations)", "https://neetcode.io/roadmap", "NeetCode")
NEETCODE_PRACTICE = link("NeetCode 150 practice list", "https://neetcode.io/practice", "NeetCode")
STRIVER_A2Z = link(
    "Striver A2Z DSA sheet",
    "https://takeuforward.org/strivers-a2z-dsa-course/strivers-a2z-dsa-course-sheet-2",
    "takeUforward",
)
LC_CONTEST = link("LeetCode weekly & biweekly contests (virtual allowed)", "https://leetcode.com/contest/", "LeetCode")
CF_CONTESTS = link("Codeforces contests & virtual participation", "https://codeforces.com/contests", "Codeforces")
TOP_150 = link("LeetCode Top Interview 150", "https://leetcode.com/studyplan/top-interview-150/", "LeetCode")
LC_75 = link("LeetCode 75 study plan", "https://leetcode.com/studyplan/leetcode-75/", "LeetCode")
SQL_50 = link("LeetCode SQL 50", "https://leetcode.com/studyplan/top-sql-50/", "LeetCode")
BLIND_75 = link(
    "Blind 75 list (by its original author)",
    "https://www.techinterviewhandbook.org/best-practice-questions/",
    "Tech Interview Handbook",
)
GRIND_75 = link("Grind 75 (customizable)", "https://www.techinterviewhandbook.org/grind75", "Tech Interview Handbook")
GFG = "GeeksforGeeks"
GFG_JAVA = link("Java interview questions", "https://www.geeksforgeeks.org/java/java-interview-questions/", GFG)
GFG_OOPS = link("OOPS interview questions", "https://www.geeksforgeeks.org/interview-prep/oops-interview-questions/", GFG)
GFG_DBMS = link("DBMS interview questions", "https://www.geeksforgeeks.org/dbms/commonly-asked-dbms-interview-questions/", GFG)
GFG_SQL = link("SQL interview questions", "https://www.geeksforgeeks.org/sql/sql-interview-questions/", GFG)
GFG_OS = link("Operating system interview questions", "https://www.geeksforgeeks.org/operating-systems/operating-systems-interview-questions/", GFG)
GFG_CN = link("Computer networks interview questions", "https://www.geeksforgeeks.org/blogs/networking-interview-questions/", GFG)
GFG_THREADS = link("Multithreading in Java", "https://www.geeksforgeeks.org/java/multithreading-in-java/", GFG)
GFG_SPRING = link("Spring interview questions", "https://www.geeksforgeeks.org/advance-java/spring-interview-questions/", GFG)
GFG_BOOT = link("Spring Boot interview questions", "https://www.geeksforgeeks.org/springboot/spring-boot-interview-questions-and-answers/", GFG)
GFG_HIBERNATE = link("Hibernate interview questions", "https://www.geeksforgeeks.org/advance-java/hibernate-interview-questions/", GFG)
GFG_MICRO = link("Microservices interview questions", "https://www.geeksforgeeks.org/advance-java/microservices-interview-questions/", GFG)
GFG_SD = link("System design interview questions", "https://www.geeksforgeeks.org/system-design/top-10-system-design-interview-questions-and-answers/", GFG)
ORACLE_CONCURRENCY = link("Oracle Java Tutorials: Concurrency", "https://docs.oracle.com/javase/tutorial/essential/concurrency/", "Oracle")
DEV_JAVA_VTHREADS = link("dev.java: Virtual threads", "https://dev.java/learn/api/virtual-threads/", "Oracle")
HACKERRANK_JAVA = link("HackerRank Java practice", "https://www.hackerrank.com/domains/java", "HackerRank")
HACKERRANK_SQL = link("HackerRank SQL practice", "https://www.hackerrank.com/domains/sql", "HackerRank")
HACKERRANK_CERT = link("HackerRank free skills certification", "https://www.hackerrank.com/skills-verification", "HackerRank")
SQLBOLT = link("SQLBolt interactive lessons", "https://sqlbolt.com/", "SQLBolt")
OSTEP = link("OSTEP: Operating Systems: Three Easy Pieces (free book)", "https://pages.cs.wisc.edu/~remzi/OSTEP/", "OSTEP")
REFACTORING_GURU = link("Refactoring.Guru design patterns catalog", "https://refactoring.guru/design-patterns/catalog", "Refactoring.Guru")
SD_PRIMER = link("System Design Primer", "https://github.com/donnemartin/system-design-primer", "GitHub")
LLD_REPO = link("Awesome Low-Level Design", "https://github.com/ashishps1/awesome-low-level-design", "GitHub")
HLD_REPO = link("Awesome System Design Resources", "https://github.com/ashishps1/awesome-system-design-resources", "GitHub")
SPRING_GUIDES = link("Official Spring guides", "https://spring.io/guides", "Spring")
BAELDUNG_BOOT = link("Baeldung Spring Boot tutorials", "https://www.baeldung.com/spring-boot", "Baeldung")
DEV_JAVA = link("dev.java official Java tutorials", "https://dev.java/learn/", "Oracle")
HF_LLM = link("Hugging Face LLM Course", "https://huggingface.co/learn/llm-course", "Hugging Face")
HF_AGENTS = link("Hugging Face AI Agents Course", "https://huggingface.co/learn/agents-course", "Hugging Face")
DLAI = link("DeepLearning.AI free short courses", "https://www.deeplearning.ai/short-courses/", "DeepLearning.AI")
OLLAMA = link("Ollama: run open LLMs locally for free", "https://ollama.com/", "Ollama")
PROMPT_GUIDE = link("Prompt Engineering Guide", "https://www.promptingguide.ai/", "DAIR.AI")
KAGGLE_LEARN = link("Kaggle Learn micro-courses", "https://www.kaggle.com/learn", "Kaggle")
GOOGLE_MLCC = link("Google Machine Learning Crash Course", "https://developers.google.com/machine-learning/crash-course", "Google")
TIH = "https://www.techinterviewhandbook.org"
PRAMP = link("Pramp free peer mock interviews", "https://www.pramp.com/", "Pramp")
AMAZON_LP = link(
    "Amazon Leadership Principles",
    "https://www.amazon.jobs/content/en/our-workplace/leadership-principles",
    "Amazon",
)


def _dsa(slug, week, name, summary, learn, sets, practice, revise="Revise: timed re-solve + pattern notes", importance=1):
    tasks = [("learn", f"Learn {name}: {learn}", 60, 1 if importance == 1 else 2, [])]
    for label, minutes, priority, problems in sets:
        tasks.append(("practice", f"{name} · {label}", minutes, priority, problems))
    if revise:
        tasks.append(("revise", f"{name} · {revise}", 45, 3, []))
    return {
        "slug": slug,
        "track": "dsa",
        "week": week,
        "name": name,
        "summary": summary,
        "importance": importance,
        "tasks": tasks,
        "resources": [NEETCODE],
        "practice": practice,
    }


def _topic(slug, track, week, name, summary, tasks, resources=(), practice=(), importance=2):
    normalized = []
    for item in tasks:
        kind, title, minutes, priority, *rest = item
        normalized.append((kind, title, minutes, priority, rest[0] if rest else []))
    return {
        "slug": slug,
        "track": track,
        "week": week,
        "name": name,
        "summary": summary,
        "importance": importance,
        "tasks": normalized,
        "resources": list(resources),
        "practice": list(practice),
    }


TOPICS = [
    # ---------------------------------------------------------------- Month 1
    _dsa(
        "arrays-hashing", 1, "Arrays & Hashing",
        "Big-O thinking, frequency maps, sets and in-place array tricks. The base of every pattern.",
        "Big-O, arrays, hash maps & frequency counting",
        [
            ("Warm-up set", 60, 1, [lc("two-sum", "Two Sum", "Easy"), lc("contains-duplicate", "Contains Duplicate", "Easy"), lc("valid-anagram", "Valid Anagram", "Easy")]),
            ("Core set", 90, 1, [lc("group-anagrams", "Group Anagrams", "Medium"), lc("top-k-frequent-elements", "Top K Frequent Elements", "Medium"), lc("product-of-array-except-self", "Product of Array Except Self", "Medium")]),
            ("Core set II", 90, 2, [lc("longest-consecutive-sequence", "Longest Consecutive Sequence", "Medium"), lc("valid-sudoku", "Valid Sudoku", "Medium"), lc("majority-element", "Majority Element", "Easy")]),
            ("Matrix challenge", 90, 3, [lc("set-matrix-zeroes", "Set Matrix Zeroes", "Medium"), lc("rotate-image", "Rotate Image", "Medium"), lc("spiral-matrix", "Spiral Matrix", "Medium")]),
        ],
        [lc_tag("hash-table", "Hash Table"), lc_tag("array", "Array"), LC_75],
    ),
    _topic(
        "java-fundamentals", "java", 1, "Java Fundamentals & OOP in Java",
        "How Java runs, memory basics, classes, constructors and the equals/hashCode contract.",
        [
            ("learn", "JDK vs JRE vs JVM, data types, stack vs heap memory", 45, 1),
            ("learn", "Classes, objects, constructors, static and final", 60, 1),
            ("learn", "Access modifiers, packages and the equals()/hashCode() contract", 60, 2),
            ("practice", "Answer 20 core Java interview questions out loud", 45, 2, [GFG_JAVA]),
        ],
        [DEV_JAVA],
        [GFG_JAVA, HACKERRANK_JAVA],
        importance=1,
    ),
    _topic(
        "oops-pillars", "core", 1, "OOPS: Four Pillars",
        "Encapsulation, abstraction, inheritance and polymorphism with real-world modelling.",
        [
            ("learn", "Encapsulation & abstraction with real-world modelling", 60, 1),
            ("learn", "Inheritance, method overriding and super", 45, 1),
            ("learn", "Polymorphism: compile-time vs runtime, dynamic dispatch", 45, 1),
            ("project", "Hands-on: model a Library Management system with classes", 60, 2),
            ("practice", "Practice: top OOPS interview questions", 45, 2, [GFG_OOPS]),
        ],
        [link("Oracle: Object-Oriented Programming Concepts", "https://docs.oracle.com/javase/tutorial/java/concepts/", "Oracle")],
        [GFG_OOPS],
        importance=1,
    ),
    _topic(
        "kickoff", "interview", 1, "Kickoff: Goals & Setup",
        "Set target companies, a study environment and an error log you will use for 6 months.",
        [
            ("learn", "Set target companies, roles and a weekly routine", 30, 2, [link("Tech Interview Handbook", f"{TIH}/", "Tech Interview Handbook")]),
        ],
        [link("Coding interview prep guide", f"{TIH}/coding-interview-prep/", "Tech Interview Handbook")],
    ),
    _dsa(
        "two-pointers-prefix", 2, "Two Pointers & Prefix Sums",
        "Opposite and same-direction pointers, plus prefix sums for O(1) range queries.",
        "two pointers (opposite & same direction) and prefix-sum templates",
        [
            ("Warm-up set", 60, 1, [lc("valid-palindrome", "Valid Palindrome", "Easy"), lc("move-zeroes", "Move Zeroes", "Easy"), lc("remove-duplicates-from-sorted-array", "Remove Duplicates from Sorted Array", "Easy")]),
            ("Core set", 90, 1, [lc("two-sum-ii-input-array-is-sorted", "Two Sum II - Input Array Is Sorted", "Medium"), lc("3sum", "3Sum", "Medium"), lc("container-with-most-water", "Container With Most Water", "Medium")]),
            ("Prefix-sum set", 90, 2, [lc("range-sum-query-immutable", "Range Sum Query - Immutable", "Easy"), lc("find-pivot-index", "Find Pivot Index", "Easy"), lc("subarray-sum-equals-k", "Subarray Sum Equals K", "Medium")]),
            ("Challenge set", 90, 3, [lc("trapping-rain-water", "Trapping Rain Water", "Hard"), lc("4sum", "4Sum", "Medium"), lc("contiguous-array", "Contiguous Array", "Medium")]),
        ],
        [lc_tag("two-pointers", "Two Pointers"), lc_tag("prefix-sum", "Prefix Sum")],
    ),
    _topic(
        "java-collections", "java", 2, "Java Collections Framework",
        "Lists, sets, maps, queues and how HashMap really works.",
        [
            ("learn", "List: ArrayList vs LinkedList, iterators and fail-fast behaviour", 60, 1),
            ("learn", "HashMap internals: hashing, buckets, treeification and resizing", 60, 1),
            ("learn", "TreeMap, PriorityQueue, Deque and Comparable vs Comparator", 60, 2),
            ("practice", "Practice: frequency counter + LRU cache with LinkedHashMap", 45, 2, [lc("lru-cache", "LRU Cache", "Medium")]),
        ],
        [link("dev.java: The Collections Framework", "https://dev.java/learn/api/collections-framework/", "Oracle")],
        [HACKERRANK_JAVA],
        importance=1,
    ),
    _topic(
        "oops-solid", "core", 2, "OOPS: SOLID & Object Relationships",
        "SOLID principles, association/aggregation/composition and composition over inheritance.",
        [
            ("learn", "Single Responsibility & Open/Closed with refactoring examples", 60, 1),
            ("learn", "Liskov Substitution, Interface Segregation & Dependency Inversion", 60, 1),
            ("learn", "Association, aggregation, composition; composition over inheritance", 45, 2),
            ("project", "Hands-on: refactor a God class using SOLID", 60, 3),
        ],
        [link("SOLID principles (Baeldung)", "https://www.baeldung.com/solid-principles", "Baeldung")],
        [GFG_OOPS],
        importance=1,
    ),
    _dsa(
        "sliding-window", 3, "Sliding Window",
        "Fixed and variable windows with counters for substring and subarray problems.",
        "fixed & variable sliding windows with hash maps",
        [
            ("Warm-up set", 60, 1, [lc("best-time-to-buy-and-sell-stock", "Best Time to Buy and Sell Stock", "Easy"), lc("maximum-average-subarray-i", "Maximum Average Subarray I", "Easy"), lc("minimum-size-subarray-sum", "Minimum Size Subarray Sum", "Medium")]),
            ("Core set", 90, 1, [lc("longest-substring-without-repeating-characters", "Longest Substring Without Repeating Characters", "Medium"), lc("longest-repeating-character-replacement", "Longest Repeating Character Replacement", "Medium"), lc("permutation-in-string", "Permutation in String", "Medium")]),
            ("Core set II", 90, 2, [lc("find-all-anagrams-in-a-string", "Find All Anagrams in a String", "Medium"), lc("fruit-into-baskets", "Fruit Into Baskets", "Medium"), lc("max-consecutive-ones-iii", "Max Consecutive Ones III", "Medium")]),
            ("Challenge set", 90, 3, [lc("minimum-window-substring", "Minimum Window Substring", "Hard"), lc("sliding-window-maximum", "Sliding Window Maximum", "Hard")]),
        ],
        [lc_tag("sliding-window", "Sliding Window"), lc_tag("string", "String")],
    ),
    _topic(
        "java-generics-streams", "java", 3, "Generics, Lambdas & Streams",
        "Type-safe generics, functional interfaces and the Streams API.",
        [
            ("learn", "Generics, bounded types and wildcards (PECS)", 60, 2),
            ("learn", "Functional interfaces, lambdas and method references", 45, 1),
            ("learn", "Streams API: map/filter/reduce, collectors and groupingBy", 60, 1),
            ("practice", "Practice: rewrite 10 loops as streams + Optional best practices", 45, 3),
        ],
        [link("dev.java: Lambda expressions", "https://dev.java/learn/lambdas/", "Oracle")],
        [HACKERRANK_JAVA],
    ),
    _topic(
        "dbms-sql-basics", "core", 3, "DBMS: Relational Model & SQL",
        "ER modelling, keys, relational algebra and everyday SQL.",
        [
            ("learn", "DBMS vs file systems, ER model and keys (super, candidate, primary, foreign)", 60, 1),
            ("learn", "SQL: DDL/DML, SELECT, WHERE, GROUP BY, HAVING, ORDER BY", 60, 1),
            ("learn", "Relational algebra and SQL logical execution order", 45, 2),
            ("practice", "Practice: LeetCode SQL 50 (problems 1-10)", 60, 2, [SQL_50]),
        ],
        [SQLBOLT, link("CMU 15-445 Database Systems (free lectures)", "https://15445.courses.cs.cmu.edu/", "CMU")],
        [SQL_50, HACKERRANK_SQL, GFG_DBMS],
        importance=1,
    ),
    _dsa(
        "stack-monotonic", 4, "Stack & Monotonic Stack",
        "Stacks, queues and monotonic stacks for next-greater and histogram problems.",
        "stacks, queues & monotonic stack templates",
        [
            ("Warm-up set", 60, 1, [lc("valid-parentheses", "Valid Parentheses", "Easy"), lc("implement-queue-using-stacks", "Implement Queue using Stacks", "Easy"), lc("next-greater-element-i", "Next Greater Element I", "Easy")]),
            ("Core set", 90, 1, [lc("min-stack", "Min Stack", "Medium"), lc("evaluate-reverse-polish-notation", "Evaluate Reverse Polish Notation", "Medium"), lc("daily-temperatures", "Daily Temperatures", "Medium")]),
            ("Core set II", 90, 2, [lc("decode-string", "Decode String", "Medium"), lc("asteroid-collision", "Asteroid Collision", "Medium"), lc("car-fleet", "Car Fleet", "Medium")]),
            ("Challenge set", 75, 3, [lc("largest-rectangle-in-histogram", "Largest Rectangle in Histogram", "Hard"), lc("maximal-rectangle", "Maximal Rectangle", "Hard")]),
        ],
        [lc_tag("stack", "Stack"), lc_tag("monotonic-stack", "Monotonic Stack")],
    ),
    _topic(
        "java-exceptions-strings", "java", 4, "Exceptions, Strings & Modern Java",
        "Exception design, the String pool, immutability and Java 17/21 features.",
        [
            ("learn", "Checked vs unchecked exceptions, try-with-resources, custom exceptions", 45, 2),
            ("learn", "String pool, StringBuilder and why String is immutable", 45, 1),
            ("learn", "Records, enums, sealed classes and pattern matching (Java 17/21)", 45, 3),
            ("practice", "Practice: Java core quiz on HackerRank", 45, 2, [HACKERRANK_JAVA]),
        ],
        [DEV_JAVA],
        [HACKERRANK_JAVA, GFG_JAVA],
    ),
    _topic(
        "dbms-advanced-sql", "core", 4, "DBMS: Joins & Advanced SQL",
        "All join types, subqueries, CTEs and window functions.",
        [
            ("learn", "Joins: inner, left, right, full, self and cross", 60, 1),
            ("learn", "Subqueries, CTEs and window functions (ROW_NUMBER, RANK, LAG)", 60, 1),
            ("learn", "Views, stored procedures and triggers", 45, 3),
            ("practice", "Practice: LeetCode SQL 50 (problems 11-30)", 75, 2, [SQL_50]),
        ],
        [SQLBOLT],
        [SQL_50, HACKERRANK_SQL, GFG_SQL],
        importance=1,
    ),
    # ---------------------------------------------------------------- Month 2
    _dsa(
        "binary-search", 5, "Binary Search",
        "Binary search on indices, rotated arrays and on the answer space.",
        "binary search on index & on answer space",
        [
            ("Warm-up set", 60, 1, [lc("binary-search", "Binary Search", "Easy"), lc("search-insert-position", "Search Insert Position", "Easy"), lc("find-first-and-last-position-of-element-in-sorted-array", "Find First and Last Position of Element in Sorted Array", "Medium")]),
            ("Core set", 90, 1, [lc("search-a-2d-matrix", "Search a 2D Matrix", "Medium"), lc("find-minimum-in-rotated-sorted-array", "Find Minimum in Rotated Sorted Array", "Medium"), lc("search-in-rotated-sorted-array", "Search in Rotated Sorted Array", "Medium")]),
            ("Answer-space set", 90, 1, [lc("koko-eating-bananas", "Koko Eating Bananas", "Medium"), lc("capacity-to-ship-packages-within-d-days", "Capacity To Ship Packages Within D Days", "Medium"), lc("find-peak-element", "Find Peak Element", "Medium")]),
            ("Challenge set", 90, 3, [lc("time-based-key-value-store", "Time Based Key-Value Store", "Medium"), lc("median-of-two-sorted-arrays", "Median of Two Sorted Arrays", "Hard")]),
        ],
        [lc_tag("binary-search", "Binary Search")],
    ),
    _topic(
        "dbms-normalization-indexing", "core", 5, "DBMS: Normalization & Indexing",
        "Functional dependencies, normal forms, B+ tree indexes and query plans.",
        [
            ("learn", "Functional dependencies, 1NF-3NF and BCNF", 60, 1),
            ("learn", "Denormalization trade-offs", 30, 3),
            ("learn", "Indexing: B/B+ trees, clustered vs non-clustered, composite indexes", 60, 1),
            ("practice", "Read query plans with EXPLAIN on a sample database", 45, 3),
        ],
        [link("Use The Index, Luke!", "https://use-the-index-luke.com/", "use-the-index-luke.com")],
        [GFG_DBMS, SQL_50],
        importance=1,
    ),
    _topic(
        "java-concurrency-1", "java", 5, "Java Concurrency I: Threads & Synchronization",
        "Threads, the Java Memory Model, synchronized/volatile and producer-consumer.",
        [
            ("learn", "Threads, Runnable vs Callable and the thread lifecycle", 45, 1),
            ("learn", "synchronized, volatile and the Java Memory Model (happens-before)", 60, 1),
            ("project", "Implement producer-consumer with wait/notify", 60, 2),
            ("practice", "Practice: multithreading interview questions", 30, 2, [GFG_THREADS]),
        ],
        [ORACLE_CONCURRENCY],
        [GFG_THREADS],
        importance=1,
    ),
    _dsa(
        "linked-list", 6, "Linked List & Fast/Slow Pointers",
        "Pointer manipulation, dummy nodes, cycle detection and in-place reversal.",
        "dummy nodes, in-place reversal and Floyd's cycle detection",
        [
            ("Warm-up set", 60, 1, [lc("reverse-linked-list", "Reverse Linked List", "Easy"), lc("merge-two-sorted-lists", "Merge Two Sorted Lists", "Easy"), lc("middle-of-the-linked-list", "Middle of the Linked List", "Easy"), lc("linked-list-cycle", "Linked List Cycle", "Easy")]),
            ("Core set", 90, 1, [lc("palindrome-linked-list", "Palindrome Linked List", "Easy"), lc("remove-nth-node-from-end-of-list", "Remove Nth Node From End of List", "Medium"), lc("reorder-list", "Reorder List", "Medium")]),
            ("Core set II", 90, 2, [lc("add-two-numbers", "Add Two Numbers", "Medium"), lc("copy-list-with-random-pointer", "Copy List with Random Pointer", "Medium"), lc("linked-list-cycle-ii", "Linked List Cycle II", "Medium")]),
            ("Challenge set", 90, 3, [lc("find-the-duplicate-number", "Find the Duplicate Number", "Medium"), lc("lru-cache", "LRU Cache", "Medium"), lc("merge-k-sorted-lists", "Merge k Sorted Lists", "Hard")]),
        ],
        [lc_tag("linked-list", "Linked List")],
    ),
    _topic(
        "dbms-transactions", "core", 6, "DBMS: Transactions & Concurrency Control",
        "ACID, isolation levels and anomalies, locking, MVCC and deadlocks.",
        [
            ("learn", "ACID properties and transaction states", 45, 1),
            ("learn", "Isolation levels and anomalies (dirty, non-repeatable, phantom reads)", 60, 1),
            ("learn", "Two-phase locking, MVCC and deadlocks in databases", 60, 2),
            ("practice", "Practice: DBMS interview questions", 45, 2, [GFG_DBMS]),
        ],
        [link("PostgreSQL docs: Transaction Isolation", "https://www.postgresql.org/docs/current/transaction-iso.html", "PostgreSQL")],
        [GFG_DBMS],
        importance=1,
    ),
    _topic(
        "java-concurrency-2", "java", 6, "Java Concurrency II: Executors & Async",
        "Thread pools, locks, atomics, ConcurrentHashMap, CompletableFuture and virtual threads.",
        [
            ("learn", "ExecutorService, thread pools and Future", 60, 1),
            ("learn", "ReentrantLock, ReadWriteLock, atomics and ConcurrentHashMap", 60, 2),
            ("learn", "CompletableFuture and virtual threads (Java 21)", 45, 3),
            ("project", "Implement a thread-safe bounded blocking queue", 60, 2),
        ],
        [ORACLE_CONCURRENCY, DEV_JAVA_VTHREADS],
        [GFG_THREADS],
    ),
    _dsa(
        "backtracking", 7, "Recursion & Backtracking",
        "Recursion trees and the choose-explore-unchoose template for subsets, permutations and grids.",
        "recursion trees and the choose-explore-unchoose template",
        [
            ("Core set", 90, 1, [lc("subsets", "Subsets", "Medium"), lc("permutations", "Permutations", "Medium"), lc("combination-sum", "Combination Sum", "Medium")]),
            ("Core set II", 90, 2, [lc("subsets-ii", "Subsets II", "Medium"), lc("combination-sum-ii", "Combination Sum II", "Medium"), lc("letter-combinations-of-a-phone-number", "Letter Combinations of a Phone Number", "Medium")]),
            ("Grid & string set", 90, 2, [lc("word-search", "Word Search", "Medium"), lc("palindrome-partitioning", "Palindrome Partitioning", "Medium"), lc("generate-parentheses", "Generate Parentheses", "Medium")]),
            ("Challenge set", 90, 4, [lc("n-queens", "N-Queens", "Hard"), lc("sudoku-solver", "Sudoku Solver", "Hard")]),
        ],
        [lc_tag("backtracking", "Backtracking"), lc_tag("recursion", "Recursion")],
    ),
    _topic(
        "dbms-nosql-scaling", "core", 7, "DBMS: NoSQL, Replication & Sharding",
        "NoSQL families, replication, partitioning and CAP/PACELC.",
        [
            ("learn", "SQL vs NoSQL: document, key-value, wide-column and graph stores", 45, 2),
            ("learn", "Replication (leader-follower), sharding and partitioning", 60, 2),
            ("learn", "CAP, PACELC and eventual consistency", 45, 2),
        ],
        [SD_PRIMER],
        [GFG_DBMS],
    ),
    _topic(
        "jvm-gc", "java", 7, "JVM Internals & Garbage Collection",
        "Class loading, runtime data areas, JIT and modern garbage collectors.",
        [
            ("learn", "JVM architecture: class loading, runtime data areas and JIT", 60, 2),
            ("learn", "GC algorithms (G1, ZGC), memory leaks and tuning basics", 45, 3),
            ("practice", "Mock quiz: JVM + concurrency interview questions", 45, 2, [GFG_JAVA]),
        ],
        [link("Oracle: HotSpot GC tuning guide", "https://docs.oracle.com/en/java/javase/21/gctuning/", "Oracle")],
        [GFG_JAVA],
    ),
    _topic(
        "resume-presence", "interview", 7, "Resume v1 & Online Presence",
        "A one-page, impact-first resume plus a polished GitHub and LinkedIn.",
        [
            ("project", "Build a one-page resume with impact + metrics bullets", 60, 2, [link("Resume guide", f"{TIH}/resume/", "Tech Interview Handbook")]),
            ("project", "Polish GitHub & LinkedIn; pin your 2 best projects", 45, 3),
        ],
        [link("Resume guide", f"{TIH}/resume/", "Tech Interview Handbook")],
    ),
    _dsa(
        "heaps", 8, "Heaps & Priority Queues",
        "Top-K, K-way merge and the two-heaps technique.",
        "heaps, top-K, K-way merge & two heaps",
        [
            ("Warm-up set", 45, 1, [lc("kth-largest-element-in-a-stream", "Kth Largest Element in a Stream", "Easy"), lc("last-stone-weight", "Last Stone Weight", "Easy")]),
            ("Core set", 90, 1, [lc("k-closest-points-to-origin", "K Closest Points to Origin", "Medium"), lc("kth-largest-element-in-an-array", "Kth Largest Element in an Array", "Medium"), lc("top-k-frequent-words", "Top K Frequent Words", "Medium")]),
            ("Core set II", 90, 2, [lc("task-scheduler", "Task Scheduler", "Medium"), lc("reorganize-string", "Reorganize String", "Medium"), lc("design-twitter", "Design Twitter", "Medium")]),
            ("Challenge set", 75, 3, [lc("find-median-from-data-stream", "Find Median from Data Stream", "Hard"), lc("ipo", "IPO", "Hard")]),
            ("Timed practice: LeetCode virtual contest", 90, 3, [LC_CONTEST]),
        ],
        [lc_tag("heap-priority-queue", "Heap (Priority Queue)"), LC_CONTEST],
    ),
    _topic(
        "os-processes-scheduling", "core", 8, "OS: Processes, Threads & CPU Scheduling",
        "Kernel vs user mode, processes vs threads, scheduling algorithms and IPC.",
        [
            ("learn", "OS basics: kernel vs user mode and system calls", 45, 2),
            ("learn", "Processes vs threads, PCB and context switching", 60, 1),
            ("learn", "CPU scheduling: FCFS, SJF, Round Robin, priority, MLFQ (numericals)", 60, 1),
            ("learn", "IPC: pipes, shared memory and message queues", 45, 3),
        ],
        [OSTEP],
        [GFG_OS],
        importance=1,
    ),
    _topic(
        "java-revision-1", "java", 8, "Java Revision & Clean Code",
        "Flashcard revision of collections and concurrency, clean code and a free certification.",
        [
            ("revise", "Java revision: collections + concurrency flashcards", 45, 2),
            ("learn", "Clean code in Java: naming, small methods, immutability", 45, 3),
            ("practice", "Take the free HackerRank Java (Basic) certification", 45, 3, [HACKERRANK_CERT]),
        ],
        [DEV_JAVA],
        [HACKERRANK_CERT, HACKERRANK_JAVA],
    ),
    # ---------------------------------------------------------------- Month 3
    _dsa(
        "binary-trees", 9, "Binary Trees",
        "DFS (pre/in/post-order) and BFS level-order traversals, plus path problems.",
        "DFS (pre/in/post-order) & BFS level order",
        [
            ("Warm-up set", 60, 1, [lc("invert-binary-tree", "Invert Binary Tree", "Easy"), lc("maximum-depth-of-binary-tree", "Maximum Depth of Binary Tree", "Easy"), lc("same-tree", "Same Tree", "Easy"), lc("diameter-of-binary-tree", "Diameter of Binary Tree", "Easy")]),
            ("BFS set", 90, 1, [lc("binary-tree-level-order-traversal", "Binary Tree Level Order Traversal", "Medium"), lc("binary-tree-right-side-view", "Binary Tree Right Side View", "Medium"), lc("count-good-nodes-in-binary-tree", "Count Good Nodes in Binary Tree", "Medium")]),
            ("Core set", 90, 1, [lc("lowest-common-ancestor-of-a-binary-tree", "Lowest Common Ancestor of a Binary Tree", "Medium"), lc("construct-binary-tree-from-preorder-and-inorder-traversal", "Construct Binary Tree from Preorder and Inorder Traversal", "Medium"), lc("path-sum-ii", "Path Sum II", "Medium")]),
            ("Challenge set", 90, 3, [lc("binary-tree-maximum-path-sum", "Binary Tree Maximum Path Sum", "Hard"), lc("serialize-and-deserialize-binary-tree", "Serialize and Deserialize Binary Tree", "Hard")]),
        ],
        [lc_tag("binary-tree", "Binary Tree"), lc_tag("tree", "Tree")],
    ),
    _topic(
        "os-synchronization", "core", 9, "OS: Synchronization & Deadlocks",
        "Critical sections, mutexes vs semaphores, classic problems and deadlock handling.",
        [
            ("learn", "Critical section, mutex vs semaphore, spinlocks", 60, 1),
            ("learn", "Producer-consumer, readers-writers and dining philosophers", 60, 2),
            ("learn", "Deadlocks: conditions, prevention, avoidance (Banker's), detection", 60, 1),
        ],
        [OSTEP],
        [GFG_OS],
        importance=1,
    ),
    _topic(
        "spring-core", "java", 9, "Spring Core: IoC & Dependency Injection",
        "The IoC container, bean scopes and lifecycle, DI styles and AOP proxies.",
        [
            ("learn", "Spring IoC container, beans, scopes and lifecycle", 60, 1),
            ("learn", "Constructor vs setter injection, @Component, @Bean, @Configuration", 45, 1),
            ("learn", "Spring AOP basics and proxies", 45, 3),
            ("project", "Build your first Spring Boot app with start.spring.io", 45, 2, [link("Spring Initializr", "https://start.spring.io/", "Spring")]),
        ],
        [SPRING_GUIDES, BAELDUNG_BOOT],
        [GFG_SPRING],
        importance=1,
    ),
    _dsa(
        "bst-tries", 10, "BST & Tries",
        "BST invariants, in-order tricks and prefix trees for word problems.",
        "BST invariants, in-order traversal tricks & tries",
        [
            ("Core set", 90, 1, [lc("validate-binary-search-tree", "Validate Binary Search Tree", "Medium"), lc("kth-smallest-element-in-a-bst", "Kth Smallest Element in a BST", "Medium"), lc("lowest-common-ancestor-of-a-binary-search-tree", "Lowest Common Ancestor of a Binary Search Tree", "Medium")]),
            ("BST operations", 75, 2, [lc("insert-into-a-binary-search-tree", "Insert into a Binary Search Tree", "Medium"), lc("delete-node-in-a-bst", "Delete Node in a BST", "Medium"), lc("convert-sorted-array-to-binary-search-tree", "Convert Sorted Array to Binary Search Tree", "Easy")]),
            ("Trie set", 75, 1, [lc("implement-trie-prefix-tree", "Implement Trie (Prefix Tree)", "Medium"), lc("design-add-and-search-words-data-structure", "Design Add and Search Words Data Structure", "Medium")]),
            ("Challenge set", 60, 3, [lc("word-search-ii", "Word Search II", "Hard")]),
        ],
        [lc_tag("binary-search-tree", "Binary Search Tree"), lc_tag("trie", "Trie")],
    ),
    _topic(
        "os-memory", "core", 10, "OS: Memory Management & Virtual Memory",
        "Paging, segmentation, virtual memory, TLBs and page replacement.",
        [
            ("learn", "Contiguous allocation, fragmentation, paging and segmentation", 60, 1),
            ("learn", "Virtual memory, demand paging, page faults and the TLB", 60, 1),
            ("practice", "Page replacement: FIFO, LRU, Optimal + thrashing (numericals)", 60, 2),
        ],
        [OSTEP],
        [GFG_OS],
        importance=1,
    ),
    _topic(
        "spring-boot-rest", "java", 10, "Spring Boot: Building REST APIs",
        "Auto-configuration, starters, profiles, REST controllers and DTOs.",
        [
            ("learn", "Auto-configuration, starters, application.yml and profiles", 45, 1),
            ("learn", "REST controllers, DTOs, status codes and ResponseEntity", 60, 1),
            ("project", "Build: CRUD REST API for a Task resource", 90, 2, [link("Spring guide: Building a RESTful web service", "https://spring.io/guides/gs/rest-service/", "Spring")]),
        ],
        [SPRING_GUIDES, BAELDUNG_BOOT],
        [GFG_BOOT],
        importance=1,
    ),
    _dsa(
        "graphs-traversal", 11, "Graphs I: BFS, DFS & Topological Sort",
        "Graph representations, grid traversal, multi-source BFS and topological ordering.",
        "graph representations, BFS/DFS, multi-source BFS & topological sort",
        [
            ("Grid set", 75, 1, [lc("number-of-islands", "Number of Islands", "Medium"), lc("max-area-of-island", "Max Area of Island", "Medium"), lc("flood-fill", "Flood Fill", "Easy")]),
            ("Core set", 90, 1, [lc("clone-graph", "Clone Graph", "Medium"), lc("rotting-oranges", "Rotting Oranges", "Medium"), lc("01-matrix", "01 Matrix", "Medium")]),
            ("Core set II", 75, 2, [lc("pacific-atlantic-water-flow", "Pacific Atlantic Water Flow", "Medium"), lc("surrounded-regions", "Surrounded Regions", "Medium")]),
            ("Topological sort set", 75, 1, [lc("course-schedule", "Course Schedule", "Medium"), lc("course-schedule-ii", "Course Schedule II", "Medium")]),
            ("Challenge set", 60, 3, [lc("word-ladder", "Word Ladder", "Hard")]),
        ],
        [lc_tag("graph", "Graph"), lc_tag("breadth-first-search", "BFS"), lc_tag("topological-sort", "Topological Sort")],
    ),
    _topic(
        "os-filesystems-linux", "core", 11, "OS: File Systems, I/O & Linux",
        "Inodes, allocation, journaling, disk scheduling and Linux essentials.",
        [
            ("learn", "File systems: inodes, allocation methods and journaling", 45, 2),
            ("learn", "Disk scheduling (FCFS, SSTF, SCAN, C-SCAN) and I/O", 45, 3),
            ("learn", "Linux essentials: processes, signals, permissions and commands", 45, 2),
            ("practice", "Practice: OS interview questions", 45, 2, [GFG_OS]),
        ],
        [OSTEP, link("The Linux command line (free book)", "https://linuxcommand.org/tlcl.php", "LinuxCommand.org")],
        [GFG_OS],
    ),
    _topic(
        "spring-data-jpa", "java", 11, "Spring Data JPA & Hibernate",
        "Entities, repositories, relationships, the N+1 problem and transactions.",
        [
            ("learn", "JPA entities, repositories and derived queries", 60, 1),
            ("learn", "Relationships, fetch types and the N+1 problem", 60, 2),
            ("learn", "@Transactional, propagation and isolation", 45, 2),
        ],
        [link("Spring guide: Accessing data with JPA", "https://spring.io/guides/gs/accessing-data-jpa/", "Spring"), BAELDUNG_BOOT],
        [GFG_HIBERNATE],
    ),
    _dsa(
        "graphs-advanced-1", 12, "Graphs II: Union-Find, Dijkstra & MST",
        "Disjoint sets, weighted shortest paths and minimum spanning trees.",
        "Union-Find, Dijkstra, Bellman-Ford & MST (Prim/Kruskal)",
        [
            ("Union-Find set", 90, 1, [lc("redundant-connection", "Redundant Connection", "Medium"), lc("number-of-provinces", "Number of Provinces", "Medium"), lc("accounts-merge", "Accounts Merge", "Medium")]),
            ("Shortest-path set", 90, 1, [lc("network-delay-time", "Network Delay Time", "Medium"), lc("path-with-minimum-effort", "Path With Minimum Effort", "Medium"), lc("cheapest-flights-within-k-stops", "Cheapest Flights Within K Stops", "Medium")]),
            ("MST & more", 90, 2, [lc("min-cost-to-connect-all-points", "Min Cost to Connect All Points", "Medium"), lc("is-graph-bipartite", "Is Graph Bipartite?", "Medium"), lc("evaluate-division", "Evaluate Division", "Medium")]),
            ("Challenge set", 45, 3, [lc("swim-in-rising-water", "Swim in Rising Water", "Hard")]),
        ],
        [lc_tag("union-find", "Union Find"), lc_tag("shortest-path", "Shortest Path")],
    ),
    _topic(
        "cn-tcp-ip", "core", 12, "CN: OSI, TCP/IP & Transport Layer",
        "Layered models, IP addressing and subnetting, TCP vs UDP and congestion control.",
        [
            ("learn", "OSI vs TCP/IP models and encapsulation", 45, 1),
            ("learn", "IP addressing, subnetting, CIDR and NAT", 60, 2),
            ("learn", "TCP vs UDP, the 3-way handshake, flow and congestion control", 60, 1),
        ],
        [link("High Performance Browser Networking (free book)", "https://hpbn.co/", "hpbn.co")],
        [GFG_CN],
        importance=1,
    ),
    _topic(
        "spring-security", "java", 12, "Spring Boot: Validation, Errors & Security",
        "Bean validation, global error handling, the security filter chain and JWT.",
        [
            ("learn", "Bean validation and global exception handling (@ControllerAdvice)", 45, 2),
            ("learn", "Spring Security filter chain: authentication vs authorization", 60, 1),
            ("project", "Implement JWT-based stateless auth with protected routes", 75, 2),
        ],
        [link("Spring Security reference", "https://docs.spring.io/spring-security/reference/", "Spring")],
        [GFG_BOOT],
    ),
    _dsa(
        "intervals-greedy", 13, "Intervals & Greedy",
        "Sort-then-sweep interval patterns and greedy choice proofs.",
        "interval sweeps and greedy-choice arguments",
        [
            ("Interval set", 90, 1, [lc("merge-intervals", "Merge Intervals", "Medium"), lc("insert-interval", "Insert Interval", "Medium"), lc("non-overlapping-intervals", "Non-overlapping Intervals", "Medium")]),
            ("Interval set II", 60, 2, [lc("minimum-number-of-arrows-to-burst-balloons", "Minimum Number of Arrows to Burst Balloons", "Medium"), lc("interval-list-intersections", "Interval List Intersections", "Medium")]),
            ("Greedy set", 90, 1, [lc("jump-game", "Jump Game", "Medium"), lc("jump-game-ii", "Jump Game II", "Medium"), lc("gas-station", "Gas Station", "Medium")]),
            ("Greedy set II", 90, 2, [lc("hand-of-straights", "Hand of Straights", "Medium"), lc("partition-labels", "Partition Labels", "Medium"), lc("valid-parenthesis-string", "Valid Parenthesis String", "Medium")]),
            ("Challenge set", 45, 4, [lc("minimum-interval-to-include-each-query", "Minimum Interval to Include Each Query", "Hard")]),
        ],
        [lc_tag("greedy", "Greedy"), lc_tag("sorting", "Sorting")],
    ),
    _topic(
        "cn-application-layer", "core", 13, "CN: HTTP, DNS & TLS",
        "HTTP versions and caching, DNS resolution, TLS and the classic 'type a URL' walkthrough.",
        [
            ("learn", "HTTP/1.1 vs HTTP/2 vs HTTP/3, methods, status codes and caching headers", 60, 1),
            ("learn", "DNS resolution, the TLS handshake and HTTPS", 60, 1),
            ("learn", "What happens when you type a URL? End-to-end walkthrough", 45, 1),
            ("practice", "Practice: computer networks interview questions", 45, 2, [GFG_CN]),
        ],
        [link("MDN: HTTP", "https://developer.mozilla.org/en-US/docs/Web/HTTP", "MDN"), link("Cloudflare Learning Center", "https://www.cloudflare.com/learning/", "Cloudflare")],
        [GFG_CN],
        importance=1,
    ),
    _topic(
        "spring-testing-docker", "java", 13, "Testing & Containerization",
        "JUnit 5, Mockito, Spring Boot integration tests and Docker.",
        [
            ("learn", "JUnit 5 & Mockito: unit tests for services", 60, 2),
            ("learn", "Integration tests with @SpringBootTest and Testcontainers", 45, 3),
            ("project", "Dockerize the Spring Boot app (Dockerfile, layers, compose)", 60, 2, [link("Spring guide: Spring Boot with Docker", "https://spring.io/guides/gs/spring-boot-docker/", "Spring")]),
        ],
        [SPRING_GUIDES],
        [GFG_BOOT],
    ),
    # ---------------------------------------------------------------- Month 4
    _dsa(
        "dp-1d", 14, "Dynamic Programming I: 1-D",
        "State, transition and base cases; memoization vs tabulation on 1-D problems.",
        "the DP framework (state, transition, base case), memoization vs tabulation",
        [
            ("Warm-up set", 60, 1, [lc("climbing-stairs", "Climbing Stairs", "Easy"), lc("min-cost-climbing-stairs", "Min Cost Climbing Stairs", "Easy"), lc("house-robber", "House Robber", "Medium")]),
            ("Core set", 90, 1, [lc("house-robber-ii", "House Robber II", "Medium"), lc("decode-ways", "Decode Ways", "Medium"), lc("coin-change", "Coin Change", "Medium")]),
            ("Core set II", 90, 1, [lc("longest-palindromic-substring", "Longest Palindromic Substring", "Medium"), lc("palindromic-substrings", "Palindromic Substrings", "Medium"), lc("maximum-product-subarray", "Maximum Product Subarray", "Medium")]),
            ("Core set III", 90, 2, [lc("word-break", "Word Break", "Medium"), lc("longest-increasing-subsequence", "Longest Increasing Subsequence", "Medium"), lc("partition-equal-subset-sum", "Partition Equal Subset Sum", "Medium")]),
        ],
        [lc_tag("dynamic-programming", "Dynamic Programming")],
    ),
    _topic(
        "patterns-creational", "design", 14, "Design Patterns: Creational",
        "Singleton, Factory Method, Abstract Factory, Builder and Prototype.",
        [
            ("learn", "Why patterns? + thread-safe Singleton (enum, double-checked locking)", 45, 1),
            ("learn", "Factory Method & Abstract Factory", 60, 1),
            ("learn", "Builder & Prototype", 45, 2),
        ],
        [REFACTORING_GURU],
        [REFACTORING_GURU, LLD_REPO],
        importance=1,
    ),
    _topic(
        "spring-project", "java", 14, "Mini Project: Spring Boot Service",
        "Ship an 'Interview Tracker' REST service with persistence, tests and Docker.",
        [
            ("project", "Design entities & REST endpoints for an Interview Tracker", 60, 2),
            ("project", "Add JPA persistence, validation and tests", 90, 2),
            ("project", "Docker + README + push to GitHub", 45, 3),
        ],
        [SPRING_GUIDES],
        [GFG_BOOT],
    ),
    _dsa(
        "dp-2d", 15, "Dynamic Programming II: 2-D & Knapsack",
        "Grid DP, string DP (LCS, edit distance) and 0/1 & unbounded knapsack.",
        "2-D DP on grids & strings, 0/1 and unbounded knapsack",
        [
            ("Grid set", 75, 1, [lc("unique-paths", "Unique Paths", "Medium"), lc("unique-paths-ii", "Unique Paths II", "Medium"), lc("minimum-path-sum", "Minimum Path Sum", "Medium")]),
            ("String set", 90, 1, [lc("longest-common-subsequence", "Longest Common Subsequence", "Medium"), lc("edit-distance", "Edit Distance", "Medium"), lc("interleaving-string", "Interleaving String", "Medium")]),
            ("Knapsack set", 90, 1, [lc("coin-change-ii", "Coin Change II", "Medium"), lc("target-sum", "Target Sum", "Medium"), lc("maximal-square", "Maximal Square", "Medium")]),
            ("Challenge set", 90, 3, [lc("best-time-to-buy-and-sell-stock-with-cooldown", "Best Time to Buy and Sell Stock with Cooldown", "Medium"), lc("longest-increasing-path-in-a-matrix", "Longest Increasing Path in a Matrix", "Hard"), lc("distinct-subsequences", "Distinct Subsequences", "Hard")]),
        ],
        [lc_tag("dynamic-programming", "Dynamic Programming")],
    ),
    _topic(
        "patterns-structural", "design", 15, "Design Patterns: Structural",
        "Adapter, Facade, Decorator, Proxy, Composite and Flyweight.",
        [
            ("learn", "Adapter & Facade", 45, 1),
            ("learn", "Decorator & Proxy", 60, 1),
            ("learn", "Composite & Flyweight: when to use them", 45, 3),
        ],
        [REFACTORING_GURU],
        [REFACTORING_GURU, LLD_REPO],
    ),
    _topic(
        "cn-system-design", "core", 15, "CN: Networking for System Design",
        "Load balancers, proxies, CDNs, real-time transports and API styles.",
        [
            ("learn", "Load balancers (L4 vs L7), reverse proxies and CDNs", 45, 2),
            ("learn", "WebSockets, long polling and server-sent events", 45, 2),
            ("learn", "REST vs gRPC vs GraphQL", 45, 3),
        ],
        [SD_PRIMER, link("Cloudflare Learning Center", "https://www.cloudflare.com/learning/", "Cloudflare")],
        [GFG_CN],
    ),
    _topic(
        "behavioral-star", "interview", 15, "Behavioral Foundations: STAR Story Bank",
        "Learn the STAR method and draft stories mapped to leadership principles.",
        [
            ("learn", "STAR method + map your experiences to Amazon Leadership Principles", 60, 2, [AMAZON_LP]),
            ("project", "Draft 8 STAR stories (conflict, failure, ownership, impact)", 60, 2, [link("Behavioral interview guide", f"{TIH}/behavioral-interview/", "Tech Interview Handbook")]),
        ],
        [link("Behavioral interview guide", f"{TIH}/behavioral-interview/", "Tech Interview Handbook"), AMAZON_LP],
    ),
    _dsa(
        "dp-advanced", 16, "Dynamic Programming III: Hard DP",
        "Interval DP, LIS variants, DP on trees and hard string DP.",
        "interval DP, LIS variants, DP on trees & string matching",
        [
            ("Core set", 90, 1, [lc("house-robber-iii", "House Robber III", "Medium"), lc("number-of-longest-increasing-subsequence", "Number of Longest Increasing Subsequence", "Medium"), lc("partition-array-for-maximum-sum", "Partition Array for Maximum Sum", "Medium")]),
            ("Interval DP set", 90, 3, [lc("burst-balloons", "Burst Balloons", "Hard"), lc("minimum-cost-to-cut-a-stick", "Minimum Cost to Cut a Stick", "Hard")]),
            ("String matching set", 90, 3, [lc("regular-expression-matching", "Regular Expression Matching", "Hard"), lc("wildcard-matching", "Wildcard Matching", "Hard")]),
            ("Stretch set", 90, 4, [lc("russian-doll-envelopes", "Russian Doll Envelopes", "Hard"), lc("longest-valid-parentheses", "Longest Valid Parentheses", "Hard"), lc("palindrome-partitioning-ii", "Palindrome Partitioning II", "Hard")]),
        ],
        [lc_tag("dynamic-programming", "Dynamic Programming")],
        revise="DP pattern sheet: summarize 20 DP problems",
    ),
    _topic(
        "patterns-behavioral", "design", 16, "Design Patterns: Behavioral",
        "Strategy, Observer, Command, State, Template Method, Chain of Responsibility and Iterator.",
        [
            ("learn", "Strategy & Observer", 60, 1),
            ("learn", "Command, State & Template Method", 60, 1),
            ("learn", "Chain of Responsibility & Iterator", 45, 2),
            ("practice", "Spot patterns in the JDK & Spring (Iterator, BeanFactory, proxies)", 45, 3),
        ],
        [REFACTORING_GURU],
        [REFACTORING_GURU, LLD_REPO],
        importance=1,
    ),
    _topic(
        "java-spring-revision", "java", 16, "Java & Spring Interview Revision",
        "Rapid revision of the most-asked Java and Spring Boot questions.",
        [
            ("revise", "Top 50 Java interview questions: rapid revision", 60, 2, [GFG_JAVA]),
            ("revise", "Spring Boot interview questions", 45, 2, [GFG_BOOT]),
        ],
        [BAELDUNG_BOOT],
        [GFG_JAVA, GFG_BOOT],
    ),
    _dsa(
        "bits-math", 17, "Bit Manipulation & Math",
        "XOR tricks, bit counting, fast exponentiation and number manipulation.",
        "XOR tricks, masks, bit counting & fast exponentiation",
        [
            ("Bits set", 60, 1, [lc("single-number", "Single Number", "Easy"), lc("number-of-1-bits", "Number of 1 Bits", "Easy"), lc("counting-bits", "Counting Bits", "Easy"), lc("missing-number", "Missing Number", "Easy")]),
            ("Bits set II", 45, 2, [lc("reverse-bits", "Reverse Bits", "Easy"), lc("sum-of-two-integers", "Sum of Two Integers", "Medium")]),
            ("Math set", 90, 2, [lc("reverse-integer", "Reverse Integer", "Medium"), lc("powx-n", "Pow(x, n)", "Medium"), lc("multiply-strings", "Multiply Strings", "Medium"), lc("happy-number", "Happy Number", "Easy")]),
            ("Math set II", 60, 3, [lc("plus-one", "Plus One", "Easy"), lc("detect-squares", "Detect Squares", "Medium"), lc("excel-sheet-column-number", "Excel Sheet Column Number", "Easy")]),
            ("Month-4 mixed revision (10 problems)", 90, 2, [NEETCODE_PRACTICE]),
        ],
        [lc_tag("bit-manipulation", "Bit Manipulation"), lc_tag("math", "Math")],
        revise=None,
    ),
    _topic(
        "lld-fundamentals", "design", 17, "LLD Fundamentals & Parking Lot",
        "How to run an LLD interview, UML and the classic Parking Lot design.",
        [
            ("learn", "LLD interview approach: requirements, entities, classes, APIs", 45, 1),
            ("learn", "UML class & sequence diagrams for LLD", 45, 2),
            ("project", "LLD: design a Parking Lot (classes, patterns, concurrency)", 90, 1),
            ("project", "LLD: design Tic-Tac-Toe / Snake & Ladder", 60, 3),
        ],
        [LLD_REPO],
        [LLD_REPO, REFACTORING_GURU],
        importance=1,
    ),
    _topic(
        "microservices", "java", 17, "Microservices Basics",
        "Service decomposition, discovery, gateways and resilience patterns.",
        [
            ("learn", "Monolith vs microservices, service discovery and API gateway", 60, 2),
            ("learn", "Resilience: retries, circuit breakers (Resilience4j), idempotency", 45, 2),
        ],
        [link("microservices.io patterns", "https://microservices.io/patterns/", "microservices.io")],
        [GFG_MICRO],
    ),
    # ---------------------------------------------------------------- Month 5
    _dsa(
        "graphs-advanced-2", 18, "Advanced Graph Algorithms",
        "Floyd-Warshall, bridges, Euler paths, safe states and BFS on state spaces.",
        "Floyd-Warshall, bridges (Tarjan), Euler paths & BFS on state graphs",
        [
            ("Core set", 90, 2, [lc("find-eventual-safe-states", "Find Eventual Safe States", "Medium"), lc("minimum-height-trees", "Minimum Height Trees", "Medium"), lc("shortest-path-in-binary-matrix", "Shortest Path in Binary Matrix", "Medium")]),
            ("Core set II", 90, 2, [lc("find-the-city-with-the-smallest-number-of-neighbors-at-a-threshold-distance", "Find the City With the Smallest Number of Neighbors at a Threshold Distance", "Medium"), lc("possible-bipartition", "Possible Bipartition", "Medium"), lc("reconstruct-itinerary", "Reconstruct Itinerary", "Hard")]),
            ("Challenge set", 90, 4, [lc("critical-connections-in-a-network", "Critical Connections in a Network", "Hard"), lc("bus-routes", "Bus Routes", "Hard")]),
        ],
        [lc_tag("graph", "Graph"), lc_tag("shortest-path", "Shortest Path")],
        importance=2,
    ),
    _topic(
        "lld-case-studies", "design", 18, "LLD Case Studies",
        "Elevator, BookMyShow and Splitwise designs with patterns and concurrency.",
        [
            ("project", "LLD: Elevator system (State pattern, scheduling)", 90, 1),
            ("project", "LLD: Movie ticket booking (BookMyShow) with seat locking", 90, 1),
            ("project", "LLD: Splitwise (expense sharing, simplify debts)", 75, 2),
        ],
        [LLD_REPO],
        [LLD_REPO],
        importance=1,
    ),
    _topic(
        "lld-concurrency", "design", 18, "LLD: Caches, Rate Limiters & Thread-safety",
        "LRU/LFU caches, rate limiting algorithms and thread-safe components.",
        [
            ("project", "LLD: LRU & LFU cache", 60, 1, [lc("lru-cache", "LRU Cache", "Medium"), lc("lfu-cache", "LFU Cache", "Hard")]),
            ("project", "LLD: Rate limiter (token bucket, sliding window)", 60, 1),
            ("project", "LLD: thread-safe logger / pub-sub (Observer + concurrency)", 60, 3),
        ],
        [LLD_REPO],
        [LLD_REPO],
    ),
    _dsa(
        "advanced-ds", 19, "Advanced Data Structures",
        "Segment trees, Fenwick trees, monotonic deques and O(1) design structures.",
        "segment tree, Fenwick tree, monotonic deque & ordered sets",
        [
            ("Core set", 90, 2, [lc("range-sum-query-mutable", "Range Sum Query - Mutable", "Medium"), lc("my-calendar-i", "My Calendar I", "Medium"), lc("snapshot-array", "Snapshot Array", "Medium")]),
            ("Design set", 90, 2, [lc("insert-delete-getrandom-o1", "Insert Delete GetRandom O(1)", "Medium"), lc("online-stock-span", "Online Stock Span", "Medium"), lc("lfu-cache", "LFU Cache", "Hard")]),
            ("Stretch set", 90, 4, [lc("count-of-smaller-numbers-after-self", "Count of Smaller Numbers After Self", "Hard"), lc("shortest-subarray-with-sum-at-least-k", "Shortest Subarray with Sum at Least K", "Hard"), lc("sliding-window-median", "Sliding Window Median", "Hard")]),
        ],
        [lc_tag("segment-tree", "Segment Tree"), lc_tag("binary-indexed-tree", "Binary Indexed Tree")],
        importance=2,
    ),
    _topic(
        "hld-fundamentals", "design", 19, "HLD Fundamentals: Scalability & Caching",
        "The HLD interview framework, estimations, scaling, caching and consistent hashing.",
        [
            ("learn", "HLD framework: requirements, estimations (QPS, storage), APIs, data model", 60, 1),
            ("learn", "Scalability: vertical vs horizontal, stateless services, load balancing", 45, 1),
            ("learn", "Caching: cache-aside, write-through, eviction, CDN and Redis", 60, 1),
            ("learn", "Consistent hashing", 45, 2),
        ],
        [SD_PRIMER, HLD_REPO],
        [SD_PRIMER, GFG_SD],
        importance=1,
    ),
    _topic(
        "ml-foundations", "ai", 19, "ML & Deep Learning Essentials",
        "Supervised learning, overfitting, metrics, neural networks and backprop.",
        [
            ("learn", "ML basics: supervised vs unsupervised, overfitting, bias-variance, metrics", 60, 2, [GOOGLE_MLCC]),
            ("learn", "Neural networks: perceptron, backprop, gradient descent, activations", 60, 2),
            ("project", "Hands-on: train a classifier on Kaggle (free notebooks)", 60, 3, [KAGGLE_LEARN]),
        ],
        [GOOGLE_MLCC, link("Neural Networks: Zero to Hero (Karpathy)", "https://karpathy.ai/zero-to-hero.html", "karpathy.ai")],
        [KAGGLE_LEARN, GOOGLE_MLCC],
    ),
    _dsa(
        "mixed-blind75", 20, "Mixed Practice: Blind 75 Sweep",
        "Re-solve the Blind 75 by category to lock in every pattern.",
        "how to run a pattern sweep and keep an error log",
        [
            ("Sweep: arrays, strings & two pointers (6 problems)", 90, 1, [BLIND_75]),
            ("Sweep: trees & graphs (6 problems)", 90, 1, [BLIND_75]),
            ("Sweep: DP & intervals (5 problems)", 90, 2, [BLIND_75]),
            ("LeetCode weekly contest (live or virtual)", 90, 3, [LC_CONTEST]),
        ],
        [BLIND_75, GRIND_75, NEETCODE_PRACTICE],
        revise="Error-log review: re-solve failed problems",
    ),
    _topic(
        "hld-databases", "design", 20, "HLD: Databases at Scale",
        "Choosing databases, sharding, replication, consistency models and CQRS.",
        [
            ("learn", "Choosing a database in design interviews (SQL vs NoSQL)", 45, 1),
            ("learn", "Sharding strategies, hot keys and rebalancing", 60, 1),
            ("learn", "Replication, consistency models and CAP/PACELC in practice", 45, 2),
            ("learn", "Indexes, read replicas and CQRS", 45, 3),
        ],
        [SD_PRIMER, HLD_REPO],
        [SD_PRIMER],
        importance=1,
    ),
    _topic(
        "transformers-llms", "ai", 20, "Transformers, Tokens & Embeddings",
        "Attention, the Transformer, tokenization, embeddings and how LLMs are trained.",
        [
            ("learn", "Attention & the Transformer architecture", 60, 1, [link("The Illustrated Transformer", "https://jalammar.github.io/illustrated-transformer/", "Jay Alammar")]),
            ("learn", "Tokenization, embeddings and context windows", 45, 2, [HF_LLM]),
            ("learn", "How LLMs are trained: pre-training, SFT and RLHF", 45, 2),
        ],
        [HF_LLM, link("The Illustrated Transformer", "https://jalammar.github.io/illustrated-transformer/", "Jay Alammar")],
        [HF_LLM],
        importance=1,
    ),
    _topic(
        "mock-dsa-1", "interview", 20, "Mock Interview #1: DSA",
        "Your first timed peer mock to calibrate communication and speed.",
        [
            ("mock", "Peer mock: 45-minute DSA interview (think aloud)", 60, 2, [PRAMP]),
        ],
        [link("Coding interview cheatsheet", f"{TIH}/coding-interview-cheatsheet/", "Tech Interview Handbook")],
        [PRAMP],
    ),
    _dsa(
        "mixed-company", 21, "Mixed Practice: Company-tagged Sets",
        "FAANG-style mediums under time pressure.",
        "how FAANG coding rounds are scored (communication, correctness, complexity)",
        [
            ("Amazon & Google style mediums (4 problems)", 90, 1, [TOP_150]),
            ("Meta & Microsoft style mediums (4 problems)", 90, 1, [TOP_150]),
            ("Timed set: 2 mediums in 45 minutes ×2", 90, 2, [NEETCODE_PRACTICE]),
            ("Codeforces / LeetCode virtual contest", 90, 4, [CF_CONTESTS, LC_CONTEST]),
        ],
        [TOP_150, CF_CONTESTS],
    ),
    _topic(
        "hld-messaging", "design", 21, "HLD: Messaging, Microservices & Rate Limiting",
        "Queues and streams, service communication, rate limiting and observability.",
        [
            ("learn", "Message queues & streams (Kafka, SQS): delivery semantics", 60, 1),
            ("learn", "Microservice communication, API gateway, service mesh basics", 45, 2),
            ("learn", "Distributed rate limiting and idempotency keys", 45, 2),
            ("learn", "Observability: logs, metrics and tracing", 30, 3),
        ],
        [SD_PRIMER, HLD_REPO],
        [SD_PRIMER],
    ),
    _topic(
        "prompt-engineering", "ai", 21, "LLM APIs & Prompt Engineering",
        "Prompting techniques, running local LLMs for free and building an LLM endpoint.",
        [
            ("learn", "Prompting: zero/few-shot, chain-of-thought and structured output", 60, 1, [PROMPT_GUIDE]),
            ("project", "Run local LLMs for free with Ollama; call them from Java or Python", 60, 2, [OLLAMA]),
            ("project", "Build: an LLM-powered CLI or Spring AI endpoint", 75, 2, [link("Spring AI reference", "https://docs.spring.io/spring-ai/reference/", "Spring")]),
        ],
        [PROMPT_GUIDE, OLLAMA, DLAI],
        [DLAI],
        importance=1,
    ),
    _dsa(
        "hard-timed", 22, "Hard Problems & Timed Practice",
        "Hards with full write-ups and timed medium sets.",
        "attacking hard problems: brute force first, then optimize out loud",
        [
            ("Hard problem day: 2 hards with full write-ups", 90, 3, [TOP_150]),
            ("Timed set: 3 mediums in 75 minutes", 90, 1, [NEETCODE_PRACTICE]),
            ("Re-solve your 10 most-missed problems", 90, 1, [NEETCODE_PRACTICE]),
            ("LeetCode weekly contest (live or virtual)", 90, 2, [LC_CONTEST]),
        ],
        [LC_CONTEST, TOP_150],
    ),
    _topic(
        "hld-case-studies-1", "design", 22, "HLD Case Studies I",
        "URL shortener, news feed and chat system designs.",
        [
            ("project", "HLD: URL shortener (TinyURL)", 60, 1),
            ("project", "HLD: News feed / Twitter timeline", 75, 1),
            ("project", "HLD: Chat system (WhatsApp)", 75, 1),
        ],
        [SD_PRIMER, HLD_REPO],
        [SD_PRIMER],
        importance=1,
    ),
    _topic(
        "rag", "ai", 22, "RAG: Retrieval-Augmented Generation",
        "Chunking, embeddings, vector search and building a local RAG app.",
        [
            ("learn", "RAG pipeline: chunking, embeddings and vector search", 60, 1),
            ("learn", "Vector databases (pgvector, FAISS, Chroma) and similarity metrics", 45, 2),
            ("project", "Build: RAG over your own notes with a local model (Ollama)", 90, 1, [OLLAMA]),
        ],
        [DLAI, HF_LLM],
        [DLAI],
        importance=1,
    ),
    # ---------------------------------------------------------------- Month 6
    _dsa(
        "dsa-mock-rounds", 23, "DSA Mock Rounds",
        "Interview-format rounds and pattern flashcards.",
        "the 45-minute interview format: clarify, plan, code, test",
        [
            ("Mock round 1 (45 min, 2 problems, think aloud)", 60, 1, [NEETCODE_PRACTICE]),
            ("Mock round 2 with a peer", 60, 1, [PRAMP]),
            ("Pattern flashcards: arrays to heaps", 45, 2, [NEETCODE]),
            ("Pattern flashcards: trees to DP", 45, 2, [NEETCODE]),
            ("Contest practice", 90, 4, [LC_CONTEST]),
        ],
        [PRAMP, LC_CONTEST],
        revise=None,
    ),
    _topic(
        "hld-case-studies-2", "design", 23, "HLD Case Studies II",
        "Video streaming, ride-hailing, notifications and a full HLD mock.",
        [
            ("project", "HLD: YouTube/Netflix video streaming", 75, 1),
            ("project", "HLD: Uber / ride-hailing (geo-indexing)", 75, 2),
            ("project", "HLD: Notification system & distributed job scheduler", 60, 2),
            ("mock", "Mock: 45-minute HLD interview", 60, 1, [PRAMP]),
        ],
        [SD_PRIMER, HLD_REPO],
        [SD_PRIMER],
        importance=1,
    ),
    _topic(
        "rag-advanced", "ai", 23, "Advanced RAG & Evaluation",
        "Hybrid search, re-ranking, evaluation metrics and guardrails.",
        [
            ("learn", "Hybrid search, re-ranking and query rewriting", 45, 2),
            ("learn", "Evaluating RAG: faithfulness, relevance and retrieval metrics", 45, 2),
            ("learn", "Hallucinations, guardrails and prompt injection", 45, 2),
        ],
        [DLAI],
        [DLAI],
    ),
    _topic(
        "behavioral-mastery", "interview", 23, "Behavioral Interview Mastery",
        "Leadership Principles deep-dive and spoken practice.",
        [
            ("learn", "Amazon Leadership Principles deep-dive (map each LP to a story)", 60, 1, [AMAZON_LP]),
            ("practice", "Practice behavioral answers aloud (record & review)", 45, 2),
        ],
        [AMAZON_LP, link("Behavioral interview guide", f"{TIH}/behavioral-interview/", "Tech Interview Handbook")],
        [AMAZON_LP],
        importance=1,
    ),
    _dsa(
        "dsa-revision-sprint", 24, "DSA Revision Sprint",
        "The 30 must-know problems and a timed mock.",
        "spaced-repetition revision using your error log",
        [
            ("Top 30 must-know problems (part 1)", 90, 1, [BLIND_75]),
            ("Top 30 must-know problems (part 2)", 90, 1, [BLIND_75]),
            ("Timed mock: 2 problems in 45 minutes", 60, 2, [NEETCODE_PRACTICE]),
        ],
        [BLIND_75, GRIND_75],
    ),
    _topic(
        "ai-agents", "ai", 24, "AI Agents: Tool Calling, ReAct & Memory",
        "What makes an agent, tool calling, the ReAct loop, memory and planning.",
        [
            ("learn", "What makes an agent: LLM + tools + memory + planning", 45, 1, [HF_AGENTS]),
            ("learn", "Function/tool calling and the ReAct loop", 60, 1),
            ("learn", "Agent memory, state and planning patterns", 45, 2),
            ("project", "Build: a tool-using agent (search + calculator) with a local model", 90, 1, [OLLAMA]),
        ],
        [HF_AGENTS, link("Building effective agents (Anthropic)", "https://www.anthropic.com/engineering/building-effective-agents", "Anthropic")],
        [HF_AGENTS],
        importance=1,
    ),
    _topic(
        "mock-interviews", "interview", 24, "Mock Interviews: DSA, LLD & HLD",
        "Full-format mocks and structured feedback.",
        [
            ("mock", "Mock: 45-minute LLD interview", 60, 1, [PRAMP]),
            ("mock", "Mock: DSA interview with a peer", 60, 1, [PRAMP]),
            ("revise", "Review mock feedback and update your error log", 45, 2),
            ("project", "Resume v2: add your Spring Boot service and RAG/agent projects", 45, 2),
        ],
        [PRAMP],
        [PRAMP],
        importance=1,
    ),
    _dsa(
        "dsa-final-mocks", 25, "Final DSA Mocks",
        "Company-style mocks and a drill on your weakest patterns.",
        "online assessment (OA) strategy and time management",
        [
            ("Timed mock: Google-style (medium + hard)", 60, 1, [TOP_150]),
            ("Timed mock: Amazon-style OA simulation (90 min)", 90, 1, [TOP_150]),
            ("Weak-pattern drill from your analytics", 90, 1, [NEETCODE_PRACTICE]),
        ],
        [TOP_150, LC_CONTEST],
    ),
    _topic(
        "multi-agent-mcp", "ai", 25, "Multi-Agent Systems, MCP & Production AI",
        "Orchestration patterns, the Model Context Protocol and AI system design.",
        [
            ("learn", "Multi-agent patterns: orchestrator-worker, evaluator-optimizer", 45, 2),
            ("learn", "Model Context Protocol (MCP): tools, resources and servers", 45, 2, [link("Model Context Protocol", "https://modelcontextprotocol.io/", "MCP")]),
            ("learn", "AI system design: LLM gateway, caching, cost and latency", 60, 2),
            ("project", "Polish & document your AI agent project", 60, 3),
        ],
        [HF_AGENTS, link("Model Context Protocol", "https://modelcontextprotocol.io/", "MCP")],
        [HF_AGENTS],
    ),
    _topic(
        "company-prep", "interview", 25, "Company-wise Preparation",
        "Tailored prep for Amazon, Google, Meta, Microsoft, Apple and Netflix.",
        [
            ("learn", "Amazon: Leadership-Principle loop + OA patterns", 60, 1, [AMAZON_LP]),
            ("learn", "Google: coding rounds, problem solving and Googleyness", 45, 1, [link("Google: How we hire", "https://www.google.com/about/careers/applications/how-we-hire/", "Google")]),
            ("learn", "Meta & Microsoft: coding speed, product sense and behavioral", 45, 2),
            ("learn", "Apple & Netflix: domain depth and culture", 45, 3),
        ],
        [AMAZON_LP, link("Google: How we hire", "https://www.google.com/about/careers/applications/how-we-hire/", "Google")],
        [PRAMP],
        importance=1,
    ),
    _dsa(
        "dsa-final-revision", 26, "Final DSA Revision",
        "Re-solve the classics and close remaining gaps.",
        "a calm final-week revision routine",
        [
            ("Re-solve 6 classics without notes", 90, 1, [BLIND_75]),
            ("Weak-pattern final drill", 90, 2, [NEETCODE_PRACTICE]),
        ],
        [BLIND_75],
        revise=None,
    ),
    _topic(
        "final-revision", "interview", 26, "Final Revision & Mock Marathon",
        "A full mock loop and rapid-fire revision across every track.",
        [
            ("mock", "Full mock loop: DSA + LLD + HLD + behavioral", 120, 1, [PRAMP]),
            ("revise", "Rapid fire: OOPS, DBMS, OS & CN", 90, 1),
            ("revise", "Rapid fire: Java & Spring Boot", 60, 2),
            ("revise", "System design cheat sheet review", 60, 2),
            ("revise", "AI, LLM & RAG concepts review", 45, 3),
            ("learn", "Prepare questions for interviewers + interview-day logistics", 30, 3),
        ],
        [link("Tech Interview Handbook", f"{TIH}/", "Tech Interview Handbook")],
        [PRAMP],
        importance=1,
    ),
]

# Compile both full-stack paths from the same weekly slot layout. A plan schedules the
# topics of its chosen stack; the other stack's lessons become optional companions.
JAVA_TRACK = next(t for t in TRACKS if t["slug"] == "java")
TRACKS = [PYTHON_TRACK if t is JAVA_TRACK else t for t in TRACKS]
ALL_TRACKS = [*TRACKS, JAVA_TRACK]
TRACK_ORDER = {t["slug"]: i for i, t in enumerate(TRACKS)} | {"java": TRACKS.index(PYTHON_TRACK)}
STACK_TRACKS = {"python": PYTHON_TRACK, "java": JAVA_TRACK}
JAVA_MONTHS = dict(MONTHS)
JAVA_WEEK_THEMES = dict(WEEK_THEMES)
_TEMPLATES = TOPICS


def _with_guide(topic):
    guide = reading(topic["slug"], topic["name"])
    return {**topic, "resources": [guide, *(r for r in topic["resources"] if r["url"] != guide["url"])]}


def _java_topic(template):
    """A Java lesson keeps its own links and gains a direct official reference."""
    tasks = []
    for index, (kind, title, minutes, priority, links) in enumerate(template["tasks"]):
        extra = lesson_ref(template["slug"], index)
        tasks.append((kind, title, minutes, priority, [*([extra] if extra and all(l["url"] != extra["url"] for l in links) else []), *links]))
    return _with_guide({**template, "tasks": tasks})


PY_TO_JAVA: dict[str, str] = {}
STACK_TOPICS: dict[str, list[dict]] = {"python": [], "java": []}
OPTIONAL_TOPICS: dict[str, list[dict]] = {"python": [], "java": []}
# (required topic slug, required task title) -> (optional topic slug, optional task)
COMPANIONS: dict[str, dict[tuple[str, str], tuple[str, tuple]]] = {"python": {}, "java": {}}
for _template in _TEMPLATES:
    if _template["track"] == "java":
        java, python = _java_topic(_template), _with_guide(replacement(_template))
        PY_TO_JAVA[python["slug"]] = java["slug"]
        STACK_TOPICS["python"].append(python)
        STACK_TOPICS["java"].append(java)
        OPTIONAL_TOPICS["python"].append(java)
        OPTIONAL_TOPICS["java"].append(python)
        for py_task, java_task in zip(python["tasks"], java["tasks"], strict=True):
            COMPANIONS["python"][(python["slug"], py_task[1])] = (java["slug"], java_task)
            COMPANIONS["java"][(java["slug"], java_task[1])] = (python["slug"], py_task)
    else:
        STACK_TOPICS["java"].append(_with_guide(_template))
        STACK_TOPICS["python"].append(_with_guide({**_template, "tasks": [
            (kind, CROSSOVER.get(title, title), minutes, priority, [] if title in CROSSOVER and "Spring AI" in title else links)
            for kind, title, minutes, priority, links in _template["tasks"]]}))
JAVA_TO_PY = {java: python for python, java in PY_TO_JAVA.items()}
_RAPID_JAVA, _RAPID_PY = "Rapid fire: Java & Spring Boot", CROSSOVER["Rapid fire: Java & Spring Boot"]
COMPANIONS["python"][("final-revision", _RAPID_PY)] = ("java-spring-revision", ("revise", _RAPID_JAVA, 60, 2, [BAELDUNG_BOOT]))
COMPANIONS["java"][("final-revision", _RAPID_JAVA)] = ("django-revision", ("revise", _RAPID_PY, 60, 2, [
    {"title": "Python & Django Interview Revision · reference", "url": SLOTS["java-spring-revision"][2], "site": "Official documentation"}]))

TOPICS = STACK_TOPICS["python"]
OPTIONAL_JAVA = OPTIONAL_TOPICS["python"]
JAVA_COMPANIONS = {title: target for (_, title), target in COMPANIONS["python"].items()}
# Every distinct topic of both stacks, in a stable interleaved order for the shared catalog.
ALL_TOPICS: list[dict] = []
for _python, _java in zip(STACK_TOPICS["python"], STACK_TOPICS["java"], strict=True):
    ALL_TOPICS.append(_python)
    if _java["slug"] != _python["slug"]:
        ALL_TOPICS.append(_java)
TOPIC_BY_SLUG = {t["slug"]: t for t in ALL_TOPICS}

MONTHS.update({1: ("Foundations", "Arrays to stacks, object-oriented design, Python and SQL."),
               2: ("Core Patterns & Databases", "Binary search to heaps, DBMS, Python concurrency and OS basics."),
               3: ("Trees, Graphs & Systems", "Trees, graphs, OS, networking and Django REST APIs."),
               4: ("Dynamic Programming & Design Patterns", "DP, design patterns, a Django project and LLD.")})
WEEK_THEMES.update({2: "Two pointers, prefix sums, Python collections & SOLID", 3: "Sliding windows, generators & relational databases",
                    4: "Stacks, advanced SQL & Python exceptions", 6: "Linked lists, transactions & async Python",
                    7: "Backtracking, NoSQL, Python memory & your resume", 9: "Binary trees, synchronization & Django views",
                    11: "Graph traversal, file systems & the Django ORM", 14: "1-D DP, creational patterns & your Django project"})
STACK_MONTHS = {"python": MONTHS, "java": JAVA_MONTHS}
STACK_WEEK_THEMES = {"python": WEEK_THEMES, "java": JAVA_WEEK_THEMES}


def stack_of(stack: str | None) -> str:
    return stack if stack in STACK_TOPICS else "python"


def canonical_slug(slug: str) -> str:
    """Java topics share the Python topic's interview questions (the questions are language-neutral)."""
    return JAVA_TO_PY.get(slug, slug)


def stack_slug(slug: str, stack: str) -> str:
    return PY_TO_JAVA.get(slug, slug) if stack == "java" else slug


WEEKLY_MOCK_LINKS = [
    LC_CONTEST,
    PRAMP,
    HACKERRANK_CERT,
]
