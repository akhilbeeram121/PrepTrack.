"""Java full stack: a direct official reference for every daily Java & Spring Boot lesson.

Mirrors the Python & Django path, where each lesson links its official documentation.
Lists follow each topic's lesson order; shorter lists reuse their first reference.
"""
DEV = "https://dev.java/learn/"
ORACLE = "https://docs.oracle.com/"
SPRING = "https://docs.spring.io/"
GUIDES = "https://spring.io/guides/"


def ref(title: str, url: str, site: str) -> dict:
    return {"title": title, "url": url, "site": site}


BASICS = ref("Java language basics · dev.java", DEV + "language-basics/", "Official documentation")
CLASSES = ref("Classes and objects · dev.java", DEV + "classes-objects/", "Official documentation")
OOP = ref("Object-oriented programming concepts · dev.java", DEV + "oop/", "Official documentation")
COLLECTIONS = ref("The Collections Framework · dev.java", DEV + "api/collections-framework/", "Official documentation")
GENERICS = ref("Generics · dev.java", DEV + "generics/", "Official documentation")
LAMBDAS = ref("Lambda expressions · dev.java", DEV + "lambdas/", "Official documentation")
STREAMS = ref("The Stream API · dev.java", DEV + "api/streams/", "Official documentation")
EXCEPTIONS = ref("Exceptions · dev.java", DEV + "exceptions/", "Official documentation")
STRINGS = ref("Strings · dev.java", DEV + "strings/", "Official documentation")
RECORDS = ref("Records · dev.java", DEV + "records/", "Official documentation")
CONCURRENCY = ref("Concurrency · The Java Tutorials", ORACLE + "javase/tutorial/essential/concurrency/", "Official documentation")
EXECUTORS = ref("ExecutorService · Java 21 API", ORACLE + "en/java/javase/21/docs/api/java.base/java/util/concurrent/ExecutorService.html", "Official documentation")
CONCURRENCY_21 = ref("Concurrency · Java 21 core libraries", ORACLE + "en/java/javase/21/core/concurrency.html", "Official documentation")
VTHREADS = ref("Virtual threads · dev.java", DEV + "api/virtual-threads/", "Official documentation")
JVM = ref("Java virtual machine technology overview", ORACLE + "en/java/javase/21/vm/java-virtual-machine-technology-overview.html", "Official documentation")
GC = ref("HotSpot garbage collection tuning guide", ORACLE + "en/java/javase/21/gctuning/", "Official documentation")
LEARN = ref("dev.java learning paths", DEV, "Official documentation")
BEANS = ref("The IoC container · Spring Framework reference", SPRING + "spring-framework/reference/core/beans.html", "Official documentation")
AOP = ref("Aspect-oriented programming · Spring Framework reference", SPRING + "spring-framework/reference/core/aop.html", "Official documentation")
BOOT = ref("Spring Boot reference documentation", SPRING + "spring-boot/reference/", "Official documentation")
BOOT_USING = ref("Developing with Spring Boot", SPRING + "spring-boot/reference/using/index.html", "Official documentation")
SERVLET = ref("Servlet web applications · Spring Boot reference", SPRING + "spring-boot/reference/web/servlet.html", "Official documentation")
REST_GUIDE = ref("Building a RESTful web service · Spring guide", GUIDES + "gs/rest-service/", "Official documentation")
JPA_GUIDE = ref("Accessing data with JPA · Spring guide", GUIDES + "gs/accessing-data-jpa/", "Official documentation")
JPA_REF = ref("Spring Data JPA reference", SPRING + "spring-data/jpa/reference/", "Official documentation")
VALIDATION = ref("Validation · Spring Boot reference", SPRING + "spring-boot/reference/io/validation.html", "Official documentation")
SECURITY = ref("Spring Security servlet architecture", SPRING + "spring-security/reference/servlet/architecture.html", "Official documentation")
TESTING_GUIDE = ref("Testing the web layer · Spring guide", GUIDES + "gs/testing-web/", "Official documentation")
TESTING = ref("Testing · Spring Boot reference", SPRING + "spring-boot/reference/testing/index.html", "Official documentation")
IMAGES = ref("Container images · Spring Boot reference", SPRING + "spring-boot/reference/packaging/container-images/index.html", "Official documentation")
REST_TUTORIAL = ref("Building REST services with Spring · tutorial", GUIDES + "tutorials/rest/", "Official documentation")
MICRO = ref("Microservices with Spring", "https://spring.io/microservices", "Official documentation")

JAVA_REFS: dict[str, list[dict]] = {
    "java-fundamentals": [BASICS, CLASSES, OOP, BASICS],
    "java-collections": [COLLECTIONS],
    "java-generics-streams": [GENERICS, LAMBDAS, STREAMS, STREAMS],
    "java-exceptions-strings": [EXCEPTIONS, STRINGS, RECORDS, EXCEPTIONS],
    "java-concurrency-1": [CONCURRENCY],
    "java-concurrency-2": [EXECUTORS, CONCURRENCY_21, VTHREADS, CONCURRENCY_21],
    "jvm-gc": [JVM, GC, GC],
    "java-revision-1": [LEARN],
    "spring-core": [BEANS, BEANS, AOP, BOOT_USING],
    "spring-boot-rest": [BOOT_USING, SERVLET, REST_GUIDE],
    "spring-data-jpa": [JPA_GUIDE, JPA_REF, JPA_REF],
    "spring-security": [VALIDATION, SECURITY, SECURITY],
    "spring-testing-docker": [TESTING_GUIDE, TESTING, IMAGES],
    "spring-project": [REST_TUTORIAL, JPA_GUIDE, IMAGES],
    "java-spring-revision": [LEARN, BOOT],
    "microservices": [MICRO],
}


def lesson_ref(slug: str, index: int) -> dict | None:
    refs = JAVA_REFS.get(slug)
    if not refs:
        return None
    return refs[index] if index < len(refs) else refs[0]
