"""Skill- and topic-mapped interview question bank (up to 1,000 questions, top 100 VVI)."""

from __future__ import annotations

from typing import Dict, List

from src.jd_extractor import extract_jd

# Core VVI (Very Very Important) questions per skill/topic
SKILL_VVI_QUESTIONS: Dict[str, List[str]] = {
    "Manual Testing": [
        "Explain SDLC vs STLC and how testing fits into each phase.",
        "Walk through the complete Defect Life Cycle (Bug Life Cycle) from New to Closed.",
        "Differentiate between Severity and Priority with 2 real-world examples.",
        "What is the difference between Smoke Testing and Sanity Testing?",
        "Explain Functional vs Non-Functional Testing with examples.",
        "What is Regression Testing vs Retesting? When do you run each?",
        "Explain Boundary Value Analysis (BVA) and Equivalence Partitioning with an example.",
        "How do you create a Requirement Traceability Matrix (RTM)?",
        "What are Test Scenarios vs Test Cases? What fields belong in a good test case?",
        "How do you test an application when requirements are incomplete or changing?",
        "Explain Black Box, White Box, and Grey Box testing.",
        "What is User Acceptance Testing (UAT) and Alpha vs Beta testing?",
        "How do you decide when to stop testing?",
        "What is Exploratory Testing vs Ad-hoc Testing?",
        "Explain Error Guessing and State Transition Testing.",
    ],
    "API Testing": [
        "What is a REST API? Explain HTTP methods GET, POST, PUT, PATCH, DELETE.",
        "Explain HTTP status codes: 200, 201, 204, 400, 401, 403, 404, 409, 500, 503.",
        "What is the difference between PUT and PATCH?",
        "What is the difference between 401 Unauthorized and 403 Forbidden?",
        "How do you validate a JSON response body, headers, and schema?",
        "How do you test authentication (Bearer Token, API Key, OAuth) in REST APIs?",
        "What is idempotency in HTTP methods? Which methods are idempotent?",
        "How do you test negative scenarios and edge cases for an API endpoint?",
        "Explain Path Parameters vs Query Parameters vs Request Body.",
        "How do you verify that an API call persisted the right data in the database?",
    ],
    "Postman": [
        "How do you use Environments and Global/Collection Variables in Postman?",
        "How do you chain requests in Postman (extracting a token/ID from response 1 into request 2)?",
        "Write a Postman test script (pm.test) to assert status code 200 and a JSON field value.",
        "How do you run data-driven tests in Postman using Collection Runner with CSV/JSON?",
        "Explain Pre-request Scripts vs Tests tab in Postman.",
    ],
    "SQL": [
        "Explain INNER JOIN, LEFT JOIN, RIGHT JOIN, and FULL OUTER JOIN.",
        "Write a SQL query to find the 2nd highest salary without using TOP/LIMIT.",
        "Write a SQL query to find duplicate records in a table.",
        "What is the difference between WHERE and HAVING?",
        "Differentiate between DELETE, TRUNCATE, and DROP.",
        "What are Primary Key, Foreign Key, Unique, and Check constraints?",
        "Explain GROUP BY and aggregate functions (COUNT, SUM, AVG, MIN, MAX).",
        "What is a Subquery vs a Correlated Subquery vs a CTE?",
        "Explain UNION vs UNION ALL.",
        "What are Indexes in SQL and when do they slow down writes?",
        "Explain ACID properties in relational databases.",
        "What is Normalization (1NF, 2NF, 3NF)?",
    ],
    "Oracle": [
        "What is the difference between VARCHAR and VARCHAR2 in Oracle?",
        "Explain ROWNUM vs ROW_NUMBER() in Oracle SQL.",
        "How do you use NVL and COALESCE in Oracle?",
        "Explain Oracle Sequences and Triggers.",
    ],
    "Python": [
        "Differentiate between List, Tuple, Set, and Dictionary in Python.",
        "How does memory management and garbage collection work in Python?",
        "Explain list comprehension and dictionary comprehension with examples.",
        "What are decorators and generators in Python?",
        "Explain *args and **kwargs.",
        "How do you handle exceptions (try/except/else/finally) in Python?",
        "Explain shallow copy vs deep copy.",
        "What is the difference between == and is in Python?",
        "Explain OOP concepts in Python: inheritance, polymorphism, encapsulation, abstraction.",
        "How do you read/write JSON and CSV files in Python?",
    ],
    "Java": [
        "Explain JDK vs JRE vs JVM.",
        "Differentiate between == and .equals() in Java.",
        "Explain Method Overloading vs Method Overriding.",
        "What is the difference between Abstract Class and Interface?",
        "Explain ArrayList vs LinkedList vs HashMap.",
        "What is Exception Handling (Checked vs Unchecked exceptions) in Java?",
        "Explain static, final, and this/super keywords.",
    ],
    "Selenium": [
        "Explain Implicit Wait, Explicit Wait (WebDriverWait), and Fluent Wait.",
        "How do you handle dynamic web elements in Selenium (XPath axes, CSS selectors)?",
        "How do you handle dropdowns (Select class), alerts, frames, and multiple windows?",
        "Explain StaleElementReferenceException and how to resolve it.",
        "What is the Page Object Model (POM) and why is it used?",
        "Differentiate between findElement() and findElements().",
        "How do you take screenshots on test failure in Selenium?",
    ],
    "Playwright": [
        "Why is Playwright faster/more reliable than Selenium for modern SPAs (auto-waiting)?",
        "Explain Browser, BrowserContext, and Page in Playwright.",
        "How do you handle file uploads, iframes, and network interception in Playwright?",
    ],
    "Pytest": [
        "What are Pytest fixtures and fixture scopes (function, module, session)?",
        "How do you run data-driven tests using @pytest.mark.parametrize?",
        "How do you skip or mark expected failures in Pytest?",
    ],
    "Data Structures": [
        "Compare Array, Linked List, Stack, and Queue with time complexities.",
        "How does a Hash Table / HashMap work and how are collisions handled?",
        "Explain Binary Search and its time/space complexity.",
    ],
    "Algorithms": [
        "Compare QuickSort, MergeSort, and BubbleSort.",
        "Explain BFS vs DFS graph traversal.",
        "Explain Big-O notation with O(1), O(log n), O(n), O(n log n), O(n^2).",
    ],
    "Operating Systems": [
        "Explain Process vs Thread.",
        "What is Deadlock and what are its 4 necessary conditions?",
        "Explain Virtual Memory and Paging.",
    ],
    "Agile": [
        "Explain Scrum ceremonies: Sprint Planning, Daily Standup, Sprint Review, Retrospective.",
        "What is the difference between Product Backlog and Sprint Backlog?",
        "What is a User Story and Acceptance Criteria?",
    ],
}

TOPIC_SUBTOPICS: Dict[str, List[str]] = {
    "Manual Testing": ["SDLC & STLC", "Test Plan & Strategy", "Test Case Design (BVA, EP)", "Defect Life Cycle & Triage", "Smoke, Sanity, Regression, UAT"],
    "API Testing": ["HTTP Methods & Status Codes", "Headers & Auth (Bearer/OAuth)", "JSON Schema & Payload Validation", "Negative & Boundary API Cases", "DB Verification"],
    "SQL": ["Joins (INNER, LEFT, RIGHT)", "GROUP BY & HAVING", "Subqueries & CTEs", "Constraints & Normalization", "Indexes & Query Tuning"],
    "Python": ["Core Data Structures", "OOP & Design", "File I/O & JSON/CSV", "Exception Handling", "Pytest & Scripting"],
    "Selenium": ["Locators (XPath, CSS)", "Waits & Synchronization", "Alerts, Frames, Windows", "Page Object Model (POM)", "Exception Handling"],
    "Java": ["OOP Principles", "Collections Framework", "Exception Handling", "JVM Architecture"],
    "Agile": ["Scrum Ceremonies", "User Stories & Acceptance Criteria", "Defect Triage in Sprints"],
}

SCENARIO_TEMPLATES = [
    "Scenario #{idx}: How would you design positive and negative test cases for {skill} in a production release?",
    "Scenario #{idx}: Describe a real or practice bug you encountered related to {skill} and how you debugged it.",
    "Scenario #{idx}: How would you automate or validate {skill} under tight sprint deadlines?",
    "Scenario #{idx}: What edge cases and security/validation checks are critical when testing {skill}?",
    "Scenario #{idx}: Explain how you would verify {skill} integration with backend databases and APIs.",
    "Scenario #{idx}: If a test involving {skill} fails intermittently in CI/CD, how do you diagnose the root cause?",
    "Scenario #{idx}: Compare two approaches or tools you could use for {skill} and justify your choice.",
    "Scenario #{idx}: How do you document test results and metrics for {skill} for stakeholders?",
]


def build_jd_study_plan(jd_text: str) -> Dict:
    """
    Extract structured skills, topics, subtopics, and up to 1,000 interview questions
    (first 100 marked Very Very Important) for a saved job description.
    """
    jd = extract_jd(jd_text) if jd_text.strip() else extract_jd("QA Engineer\nSkills: Manual Testing, SQL, API Testing, Python")
    skills = jd.skills or ["Manual Testing", "SQL", "API Testing", "Python"]

    topics: List[str] = []
    subtopics: Dict[str, List[str]] = {}
    for sk in skills:
        topics.append(sk)
        if sk in TOPIC_SUBTOPICS:
            subtopics[sk] = TOPIC_SUBTOPICS[sk]
        else:
            subtopics[sk] = [f"{sk} Fundamentals", f"{sk} Practical Scenarios", f"{sk} Debugging & Best Practices"]

    questions: List[Dict[str, str]] = []

    # 1. Add VVI (Very Very Important) curated questions for matched JD skills first
    for sk in skills:
        for q in SKILL_VVI_QUESTIONS.get(sk, []):
            questions.append({"skill": sk, "priority": "VVI", "question": q})

    # 2. Fill remaining VVI slots (up to 100) from other core QA/SWE VVI questions
    for sk, q_list in SKILL_VVI_QUESTIONS.items():
        if len(questions) >= 100:
            break
        if sk not in skills:
            for q in q_list:
                if len(questions) >= 100:
                    break
                questions.append({"skill": sk, "priority": "VVI", "question": q})

    # Pad up to 100 VVI with focused JD scenario questions if needed
    idx = 1
    while len(questions) < 100:
        sk = skills[(idx - 1) % len(skills)]
        tmpl = SCENARIO_TEMPLATES[(idx - 1) % len(SCENARIO_TEMPLATES)]
        questions.append({"skill": sk, "priority": "VVI", "question": tmpl.format(idx=idx, skill=sk)})
        idx += 1

    # 3. Expand up to 1,000 total practice questions (positions 101..1000)
    all_topics = list(dict.fromkeys(skills + list(SKILL_VVI_QUESTIONS.keys())))
    while len(questions) < 1000:
        sk = all_topics[(idx - 1) % len(all_topics)]
        tmpl = SCENARIO_TEMPLATES[(idx - 1) % len(SCENARIO_TEMPLATES)]
        questions.append({"skill": sk, "priority": "Practice", "question": tmpl.format(idx=idx, skill=sk)})
        idx += 1

    return {
        "job_title": jd.job_title,
        "company": jd.company,
        "skills_needed": skills,
        "topics": topics,
        "subtopics": subtopics,
        "questions": questions[:1000],
    }
