"""2-3 free YouTube lessons per roadmap topic (Striver and Abdul Bari for DSA).

Every video ID was checked against YouTube's oEmbed endpoint when this file was written.
"""
from __future__ import annotations

SITE = "YouTube"


def _v(video_id: str, title: str, channel: str) -> dict:
    return {"title": title, "url": f"https://www.youtube.com/watch?v={video_id}", "site": SITE, "channel": channel}


VIDEOS: dict[str, list[dict]] = {
    "arrays-hashing": [
        _v('KEs5UyBJ39g', 'Hashing | Maps | Time Complexity | Collisions | Division Rule of Hashing | Strivers A2Z DSA Course', 'take U forward'),
        _v('FPu9Uld7W-E', 'Time and Space Complexity - Strivers A2Z DSA Course', 'take U forward'),
        _v('mFY0J5W8Udk', 'Hashing Technique - Simplified', 'Abdul Bari'),
    ],
    "two-pointers-prefix": [
        _v('UXDSeD9mN-k', '2 Sum Problem | 2 types of the same problem for Interviews | Brute-Better-Optimal', 'take U forward'),
        _v('DhFh8Kw7ymk', '3 Sum | Brute - Better - Optimal with Codes', 'take U forward'),
        _v('xvNwoz-ufXA', 'Count Subarray sum Equals K | Brute - Better -Optimal', 'take U forward'),
    ],
    "sliding-window": [
        _v('9kdHxplyl5I', 'L1. Introduction to Sliding Window and 2 Pointers | Templates | Patterns', 'take U forward'),
        _v('-zSxTJkcdAo', 'L3. Longest Substring Without Repeating Characters | 2 Pointers and Sliding Window Playlist', 'take U forward'),
        _v('WJaij9ffOIY', 'L12. Minimum Window Substring | 2 Pointers and Sliding Window Playlist', 'take U forward'),
    ],
    "stack-monotonic": [
        _v('tqQ5fTamIN4', 'L1. Introduction to Stack and Queue | Implementation using Data Structures', 'take U forward'),
        _v('e7XQLtOQM3I', 'L5. Next Greater Element | Stack and Queue Playlist', 'take U forward'),
        _v('Bzat9vgD0fs', 'L12. Largest Rectangle in Histogram | Stack and Queue Playlist', 'take U forward'),
    ],
    "binary-search": [
        _v('MHf6awe89xw', 'BS-1. Binary Search Introduction | Real Life Example | Iterative | Recursive | Overflow Cases', 'take U forward'),
        _v('5qGrJbHhqFs', 'BS-4. Search Element in Rotated Sorted Array - I', 'take U forward'),
        _v('C2apEw9pgtw', '2.6.1 Binary Search Iterative Method', 'Abdul Bari'),
    ],
    "linked-list": [
        _v('Nq7ok-OyEpg', 'L1. Introduction to LinkedList | Traversal | Length | Search an Element', 'take U forward'),
        _v('D2vI2DNJGd8', 'L9. Reverse a LinkedList | Iterative and Recursive', 'take U forward'),
        _v('wiOo4DC5GGA', 'L14. Detect a loop or cycle in LinkedList | With proof and Intuition', 'take U forward'),
    ],
    "backtracking": [
        _v('yVdKa8dnKiE', 'Re 1. Introduction to Recursion | Recursion Tree | Stack Space | Strivers A2Z DSA Course', 'take U forward'),
        _v('AxNNVECce8c', 'L6. Recursion on Subsequences | Printing Subsequences', 'take U forward'),
        _v('xFv_Hl4B83A', '6.1 N Queens Problem using Backtracking', 'Abdul Bari'),
    ],
    "heaps": [
        _v('HqPJF2L5h9U', '2.6.3 Heap - Heap Sort - Heapify - Priority Queues', 'Abdul Bari'),
        _v('1zktEppsdig', 'L25. Merge K Sorted Lists | Multiple Approaches', 'take U forward'),
        _v('hW8PrQrvMNc', '1 Heap Introduction and Identification', 'Aditya Verma'),
    ],
    "binary-trees": [
        _v('_ANrF3FJm7I', 'L1. Introduction to Trees | Types of Trees', 'take U forward'),
        _v('jmy0LaGET1I', 'L4. Binary Tree Traversals in Binary Tree | BFS | DFS', 'take U forward'),
        _v('Rezetez59Nk', 'L16. Diameter of Binary Tree | C++ | Java', 'take U forward'),
    ],
    "bst-tries": [
        _v('p7-9UvDQZ3w', 'L39. Introduction to Binary Search Tree | BST', 'take U forward'),
        _v('f-sj7I5oXEI', 'L46. Check if a tree is a BST or BT | Validate a BST', 'take U forward'),
        _v('dBGUmUQhjaM', 'L1. Implement TRIE | INSERT | SEARCH | STARTSWITH', 'take U forward'),
    ],
    "graphs-traversal": [
        _v('-tgVpUgsQ5k', 'G-5. Breadth-First Search (BFS) | C++ and Java | Traversal Technique in Graphs', 'take U forward'),
        _v('5lZ0iJMrUMk', 'G-21. Topological Sort Algorithm | DFS', 'take U forward'),
        _v('pcKY4hjDrxk', '5.1 Graph Traversals - BFS & DFS -Breadth First Search and Depth First Search', 'Abdul Bari'),
    ],
    "graphs-advanced-1": [
        _v('aBxjDBC4M1U', 'G-46. Disjoint Set | Union by Rank | Union by Size | Path Compression', 'take U forward'),
        _v('V6H1qAeB-l4', "G-32. Dijkstra's Algorithm - Using Priority Queue - C++ and Java - Part 1", 'take U forward'),
        _v('4ZlRH0eK-qQ', '3.5 Prims and Kruskals Algorithms - Greedy Method', 'Abdul Bari'),
    ],
    "intervals-greedy": [
        _v('IexN60k62jo', 'Merge Overlapping Intervals | Brute, Optimal with Precise TC analysis', 'take U forward'),
        _v('mKfhTotEguk', 'L7. N Meeting in One Room | Greedy Algorithms Playlist', 'take U forward'),
        _v('ARvQcqJ_-NY', '3. Greedy Method - Introduction', 'Abdul Bari'),
    ],
    "dp-1d": [
        _v('tyB0ztf0DNY', 'DP 1. Introduction to Dynamic Programming | Memoization | Tabulation | Space Optimization Techniques', 'take U forward'),
        _v('mLfjzJsN8us', 'DP 2. Climbing Stairs | Learn How to Write 1D Recurrence Relations', 'take U forward'),
        _v('5dRGRueKU3M', '4 Principle of Optimality - Dynamic Programming introduction', 'Abdul Bari'),
    ],
    "dp-2d": [
        _v('sdE0A2Oxofw', 'DP 8. Grid Unique Paths | Learn Everything about DP on Grids | ALL TECHNIQUES 🔥', 'take U forward'),
        _v('GqOmJHQZivw', 'DP 19. 0/1 Knapsack | Recursion to Single Array Space Optimised Approach | DP on Subsequences', 'take U forward'),
        _v('nLmhmB6NzcM', '4.5 0/1 Knapsack - Two Methods - Dynamic Programming', 'Abdul Bari'),
    ],
    "dp-advanced": [
        _v('ekcwMsSIzVc', 'DP 41. Longest Increasing Subsequence | Memoization', 'take U forward'),
        _v('vRVfmbCFW7Y', 'DP 48. Matrix Chain Multiplication | MCM | Partition DP Starts 🔥', 'take U forward'),
        _v('prx1psByp7U', '4.3 Matrix Chain Multiplication - Dynamic Programming', 'Abdul Bari'),
    ],
    "bits-math": [
        _v('qQd-ViW7bfk', "L1. Introduction to Bit Manipulation | 1's 2's Compliment | Bit Operators", 'take U forward'),
        _v('nttpF8kwgd4', 'L2. Must Know Tricks in Bit Manipulation | Swap two numbers without third variable', 'take U forward'),
        _v('1xNbjMdbjug', 'Basic Maths for DSA | Euclidean Algorithm | Strivers A2Z DSA Course', 'take U forward'),
    ],
    "graphs-advanced-2": [
        _v('R6uoSjZ2imo', "G-54. Strongly Connected Components - Kosaraju's Algorithm", 'take U forward'),
        _v('qrAub5z8FeA', "G-55. Bridges in Graph - Using Tarjan's Algorithm of time in and low time", 'take U forward'),
        _v('oNI0rf2P9gE', '4.2 All Pairs Shortest Path (Floyd-Warshall) - Dynamic Programming', 'Abdul Bari'),
    ],
    "advanced-ds": [
        _v('-dUiRtJ8ot0', 'Segment Tree: Build and Query | Live Coding..', 'take U forward'),
        _v('rwXVCELcrqU', 'Lazy Propagation in Segment Tree | Point and Range Updates | Live Coding', 'take U forward'),
        _v('9uaXG62Y8Uw', 'Fenwick Tree Tutorial | Foolw-up problem from Codeforces | Check first comment before starting', 'take U forward'),
    ],
    "mixed-blind75": [
        _v('WNtzUR_MwUQ', "🔴 Striver's SDE sheet | Take every concept from every problem in the sheet and be Placement Ready!", 'take U forward'),
        _v('AHZpyENo7k4', "Kadane's Algorithm | Maximum Subarray Sum | Finding and Printing", 'take U forward'),
        _v('0pqPalQbPdc', 'How to EASILY solve LeetCode problems', 'NeetCode'),
    ],
    "mixed-company": [
        _v('qtVh-XEpsJo', 'Longest Substring Without Repeating Characters | Amazon', 'take U forward'),
        _v('oO5uLE7EUlM', 'Longest Consecutive Sequence | Google Interview Question | Brute Better Optimal', 'take U forward'),
        _v('_rgTlyky1uQ', 'DP 10. Minimum Path Sum in Grid | Asked to me In Microsoft Internship Interview | DP on GRIDS', 'take U forward'),
    ],
    "hard-timed": [
        _v('0e4bZaP3MDI', 'Reverse Pairs | Hard Interview Question', 'take U forward'),
        _v('F9c7LpRZWVQ', 'BS-21. Median of two Sorted Arrays of Different Sizes | Binary Search Approach With Intuition', 'take U forward'),
        _v('Yz4LlDSlkns', 'DP 51. Burst Balloons | Partition DP | Interactive G-Meet Session Update', 'take U forward'),
    ],
    "dsa-mock-rounds": [
        _v('zxIaE_5_jl4', '❌ do this in a DSA interview without asking!', 'take U forward'),
        _v('3Q_oYDQ2whs', 'Google Coding Interview With A College Student', 'Clément Mihailescu'),
        _v('c6zu897JVQY', 'Google Coding Interview With a Meta Software Engineer', 'Sajjaad Khader'),
    ],
    "dsa-revision-sprint": [
        _v('eQCS_v3bw0Q', 'L7. All Kind of Patterns in Recursion | Print All | Print one | Count', 'take U forward'),
        _v('ft0owvS5tQA', 'Top 6 Coding Interview Concepts (Data Structures & Algorithms)', 'NeetCode'),
        _v('Z_c4byLrNBU', 'Data Structure and Algorithm Patterns for LeetCode Interviews – Tutorial', 'freeCodeCamp.org'),
    ],
    "dsa-final-mocks": [
        _v('1qw5ITr3k9E', 'Software Engineering Job Interview – Full Mock Interview', 'freeCodeCamp.org'),
        _v('Ebyesd3mPAA', 'Google Coding Interview With a Google Software Engineer', 'Sajjaad Khader'),
        _v('56QSCo2gBfA', 'Coding Mock Interview - Move All Zeros To End Of Array (with Google SWE)', 'Aced (formerly Exponent)'),
    ],
    "dsa-final-revision": [
        _v('ogjf7ORKfd8', 'Merge Sort | Algorithm | Pseudocode | Dry Run | Code | Strivers A2Z DSA Course', 'take U forward'),
        _v('ddsP7NecEBk', 'Asymptotic Notations - Simplified', 'Abdul Bari'),
        _v('8wysIxzqgPI', 'My Brain after 569 Leetcode Problems', 'NeetCode'),
    ],
    "oops-pillars": [
        _v('pTB0EiLXUC8', 'Object-Oriented Programming, Simplified', 'Programming with Mosh'),
        _v('MIYbPZCk34k', '1. OOPs Concept in Java with Examples | 4 Pillars of Object Oriented Programming (OOPs)', 'Concept && Coding - by Shrayansh'),
        _v('46T2wD3IuhM', 'OOP 3 | Principles - Inheritance, Polymorphism, Encapsulation, Abstraction', 'Kunal Kushwaha'),
    ],
    "oops-solid": [
        _v('vF9dPveOEyo', 'SOLID Principles in System Design | Complete Explanation', 'Gate Smashers'),
        _v('-UjjfzJ574w', '1. Live LLD session | SOLID principles and Approach to solve Low Level Design Interview questions', 'Concept && Coding - by Shrayansh'),
        _v('kF7rQmSRlq0', 'SOLID Principles: Do You Really Understand Them?', 'Alex Hyett'),
    ],
    "dbms-sql-basics": [
        _v('3EJlovevfcA', 'Lec-2: Introduction to DBMS (Database Management System) With Real life examples | What is DBMS', 'Gate Smashers'),
        _v('mMxjKFiIKxs', 'Lec-9: What is CANDIDATE KEY and PRIMARY key | Full Concept | Most suitable examples | DBMS', 'Gate Smashers'),
        _v('7S_tz1z_5bA', 'SQL Course for Beginners [Full Course]', 'Programming with Mosh'),
    ],
    "dbms-advanced-sql": [
        _v('zYH-e6tUYbw', 'Lec-43: Introduction to Joins and its types | Need of Joins with example | DBMS', 'Gate Smashers'),
        _v('am-uqbQxczo', 'Nested Query vs JOIN in SQL', 'Gate Smashers'),
        _v('Ww71knvhQ-s', 'SQL Window Function | How to write SQL Query using RANK, DENSE RANK, LEAD/LAG | SQL Queries Tutorial', 'techTFQ'),
    ],
    "dbms-normalization-indexing": [
        _v('5GDTIUVlHB8', 'Lec-24: Introduction to Normalization | Insertion, Deletion & Updation Anomaly', 'Gate Smashers'),
        _v('EGEwkad_llA', 'Lec-33: All Normal Forms with Real life examples | 1NF 2NF 3NF BCNF 4NF 5NF | All in One', 'Gate Smashers'),
        _v('E--yzX05_k8', 'Lec-107: Why Indexing is used | Indexing Beginning | DBMS', 'Gate Smashers'),
    ],
    "dbms-transactions": [
        _v('-GS0OxFJsYQ', 'Lec-88: ACID Properties of a Transaction | Database Management System', 'Gate Smashers'),
        _v('1pUaEDNLWi4', 'Lec-102: 2 Phase Locking(2PL) Protocol in Transaction Concurrency Control | DBMS', 'Gate Smashers'),
        _v('GAe5oB742dw', 'ACID Properties in Databases With Examples', 'ByteByteGo'),
    ],
    "dbms-nosql-scaling": [
        _v('5faMjKuB9bc', 'What is DATABASE SHARDING?', 'Gaurav Sen'),
        _v('_1IKwnbscQU', '7 Must-know Strategies to Scale Your Database', 'ByteByteGo'),
        _v('mD_znL0C7JE', "NoSQL vs SQL: What's better?", 'Gaurav Sen'),
    ],
    "os-processes-scheduling": [
        _v('ITc09gOrqZk', 'L-1.11: Process Vs Threads in Operating System', 'Gate Smashers'),
        _v('zFnrUVqtiOY', 'L-2.1: Process Scheduling Algorithms (Preemption Vs Non-Preemption) | CPU Scheduling in OS', 'Gate Smashers'),
        _v('TxjIlNYRZ5M', 'L-2.7: Round Robin(RR) CPU Scheduling Algorithm with Example', 'Gate Smashers'),
    ],
    "os-synchronization": [
        _v('eoGkJWgxurQ', 'L-3.8: Semaphores | Wait, Signal Operation | Counting Semaphore | Example| Operating system', 'Gate Smashers'),
        _v('hh9g5kKl_aE', 'L-3.11: Solution of Producer Consumer Problem using Semaphore | Operating System', 'Gate Smashers'),
        _v('rWFH6PLOIEI', 'L-4.1: DEADLOCK concept | Example | Necessary condition | Operating System', 'Gate Smashers'),
    ],
    "os-memory": [
        _v('6c-mOFZwP_8', 'L-5.9: What is Paging | Memory management | Operating System', 'Gate Smashers'),
        _v('o2_iCzS9-ZQ', 'L-5.19: Virtual Memory | Page fault | Significance of virtual memory | Operating System', 'Gate Smashers'),
        _v('dYIoWkCvd6A', 'L-5.25: Least Recently Used Page Replacement Algorithm | Operating System', 'Gate Smashers'),
    ],
    "os-filesystems-linux": [
        _v('0LtuQhNFFe0', 'L-7.1: File System in Operating System | Windows, Linux, Unix, Android etc.', 'Gate Smashers'),
        _v('9uoa_p8q47Y', 'L-6.3: Disk Scheduling Algorithm | Operating System', 'Gate Smashers'),
        _v('16d2lHc0Pe8', 'Linux Command Line for Beginners', 'Keep On Coding'),
    ],
    "cn-tcp-ip": [
        _v('4D55Cmj2t-A', 'Lec-2: Introduction to Computer Network | OSI MODEL in easiest Way in Hindi | Need of OSI model', 'Gate Smashers'),
        _v('GfaHdjApnhU', 'Lec-4: TCP/IP Protocol Suite | Internet Protocol Suite | OSI vs TCP/IP', 'Gate Smashers'),
        _v('qIEHUUt2Wfc', 'Lec-71: TCP connection Establishment and connection Termination | Transport layer', 'Gate Smashers'),
    ],
    "cn-application-layer": [
        _v('vhfRArT11jc', 'Lec-81: Domain Name System (DNS) in computer Networks', 'Gate Smashers'),
        _v('j9QmMEWmcfo', 'SSL, TLS, HTTPS Explained', 'ByteByteGo'),
        _v('AlkDbnbv7dk', 'What happens when you type a URL into your browser?', 'ByteByteGo'),
    ],
    "cn-system-design": [
        _v('K0Ta65OqQkY', 'What is LOAD BALANCING? ⚖️', 'Gaurav Sen'),
        _v('RI9np1LWzqw', 'What Is A CDN? How Does It Work?', 'ByteByteGo'),
        _v('4NB0NDtOwIQ', 'Proxy vs Reverse Proxy (Real-world Examples)', 'ByteByteGo'),
    ],
    "patterns-creational": [
        _v('OuNOyFg942M', '27. All Creational Design Patterns | Prototype, Singleton, Factory, AbstractFactory, Builder Pattern', 'Concept && Coding - by Shrayansh'),
        _v('EcFVTgRHJLM', 'Factory Method Pattern – Design Patterns (ep 4)', 'Christopher Okhravi'),
        _v('hUE_j6q0LTQ', 'Singleton Pattern – Design Patterns (ep 6)', 'Christopher Okhravi'),
    ],
    "patterns-structural": [
        _v('WxGtmIBZszk', '32. All Structural Design Patterns | Decorator, Proxy, Composite, Adapter, Bridge, Facade, FlyWeight', 'Concept && Coding - by Shrayansh'),
        _v('GCraGHx6gso', 'Decorator Pattern – Design Patterns (ep 3)', 'Christopher Okhravi'),
        _v('2Hp0X_baw3U', 'LLD: Adapter Design Pattern (Structural)', 'Concept && Coding - by Shrayansh'),
    ],
    "patterns-behavioral": [
        _v('DBDnUkTobaE', '41. All Behavioral Design Patterns | Strategy, Observer, State, Template, Command, Visitor, Memento', 'Concept && Coding - by Shrayansh'),
        _v('v9ejT8FO-7I', 'Strategy Pattern – Design Patterns (ep 1)', 'Christopher Okhravi'),
        _v('_BpmfnqjgzQ', 'Observer Pattern – Design Patterns (ep 2)', 'Christopher Okhravi'),
    ],
    "lld-fundamentals": [
        _v('mQM3V8E13yc', 'What is LLD (Low Level Design)', 'Concept && Coding - by Shrayansh'),
        _v('tVRyb4HaHgw', 'Parking Lot Design | Grokking The Object Oriented Design Interview Question', 'Think Software'),
        _v('P6WaVsP9cqs', 'Parking Lot System Design Interview Question and Answer in Java| Object Oriented Design| Code Decode', 'Code Decode'),
    ],
    "lld-case-studies": [
        _v('kk6QkWxz5jM', '18. Design CHESS GAME, LLD Mock Interview | Low Level Design Coding Interview Question', 'Concept && Coding - by Shrayansh'),
        _v('6UeDb7ORVPI', '22. Splitwise Simplify Debt Algorithm | LLD of Splitwise | Optimal Account Balancing | LLD Splitwise', 'Concept && Coding - by Shrayansh'),
        _v('CC7DwkQOsS0', 'BookMyShow/MovieTicketBooking - Low Level Design | Coding Interview Series | The Code Mate', 'The Code Mate'),
    ],
    "lld-concurrency": [
        _v('z9bJUPxzFOw', 'L18. Implement LRU Cache', 'take U forward'),
        _v('YXkOdWBwqaA', 'Rate Limiter System Design: Token Bucket, Leaky Bucket, Scaling', 'ByteByteGo'),
        _v('upfrQvOgC24', '28. BUG in Double-Checked Locking of Singleton Pattern & its Fix | Low Level System Design Question', 'Concept && Coding - by Shrayansh'),
    ],
    "hld-fundamentals": [
        _v('quLrc3PbuIw', 'What is System Design and how is it useful?', 'Gaurav Sen'),
        _v('xpDnVSmNFX0', 'System Design BASICS: Horizontal vs. Vertical Scaling', 'Gaurav Sen'),
        _v('dGAgxozNWFE', 'Cache Systems Every Developer Should Know', 'ByteByteGo'),
    ],
    "hld-databases": [
        _v('kkeFE6iRfMM', 'How To Choose The Right Database?', 'ByteByteGo'),
        _v('zaRkONvyGr8', 'What is CONSISTENT HASHING and Where is it used?', 'Gaurav Sen'),
        _v('GeGxgmPTe4c', 'Distributed Consensus and Data Replication strategies on the server', 'Gaurav Sen'),
    ],
    "hld-messaging": [
        _v('oUJbuFMyBDk', 'What is a MESSAGE QUEUE and Where is it used?', 'Gaurav Sen'),
        _v('-RDyEFvnTXI', 'Apache Kafka Fundamentals You Should Know', 'ByteByteGo'),
        _v('6ULyxuHKxg8', 'What is API Gateway?', 'ByteByteGo'),
    ],
    "hld-case-studies-1": [
        _v('HHUi8F_qAXM', 'How Does a URL Shortener Work?', 'ByteByteGo'),
        _v('vvhC64hQZMk', 'WHATSAPP System Design: Chat Messaging Systems for Interviews', 'Gaurav Sen'),
        _v('i7twT3x5yv8', 'System Design Interview: A Step-By-Step Guide', 'ByteByteGo'),
    ],
    "hld-case-studies-2": [
        _v('x9Hrn0oNmJM', 'How NETFLIX onboards new content: Video Processing at scale 🎥', 'Gaurav Sen'),
        _v('jPKTo1iGQiE', 'Design Youtube - System Design Interview', 'NeetCode'),
        _v('Z-0g_aJL5Fw', 'System Design Mock Interview: Design TikTok ft. Google TPM', 'Aced (formerly Exponent)'),
    ],
    "ml-foundations": [
        _v('Gv9_4yMHFhI', 'A Gentle Introduction to Machine Learning', 'StatQuest with Josh Starmer'),
        _v('aircAruvnKk', 'But what is a neural network? | Deep learning chapter 1', '3Blue1Brown'),
        _v('IHZwWFHWa-w', 'Gradient descent, how neural networks learn | Deep Learning Chapter 2', '3Blue1Brown'),
    ],
    "transformers-llms": [
        _v('wjZofJX0v4M', 'Transformers, the tech behind LLMs | Deep Learning Chapter 5', '3Blue1Brown'),
        _v('eMlx5fFNoYc', 'Attention in transformers, step-by-step | Deep Learning Chapter 6', '3Blue1Brown'),
        _v('zjkBMFhNj_g', '[1hr Talk] Intro to Large Language Models', 'Andrej Karpathy'),
    ],
    "prompt-engineering": [
        _v('1c9iyoVIwDs', '4 Methods of Prompt Engineering', 'IBM Technology'),
        _v('EWvNQjAaOHw', 'How I use LLMs', 'Andrej Karpathy'),
        _v('jrHRe9lSqqA', 'What Is a Prompt Injection Attack?', 'IBM Technology'),
    ],
    "rag": [
        _v('T-D1OfcDW1M', 'What is Retrieval-Augmented Generation (RAG)?', 'IBM Technology'),
        _v('t9IDoenf-lo', 'What is a Vector Database?', 'IBM Technology'),
        _v('wgfSDrqYMJ4', 'What are Word Embeddings?', 'IBM Technology'),
    ],
    "rag-advanced": [
        _v('00Q0G84kq3M', 'RAG vs. Fine Tuning', 'IBM Technology'),
        _v('xc63tFIIfeA', 'Why RAG Solutions Fail with Complex Documents & Vector Databases', 'IBM Technology'),
        _v('fB2JQXEH_94', 'RAG vs Agentic AI: How LLMs Connect Data for Smarter AI', 'IBM Technology'),
    ],
    "ai-agents": [
        _v('F8NKVhkZZWI', 'What are AI Agents?', 'IBM Technology'),
        _v('eHEHE2fpnWQ', 'What Are AI Agents Really About?', 'ByteByteGo'),
        _v('fXizBc03D7E', '5 Types of AI Agents: Autonomous Functions & Real-World Applications', 'IBM Technology'),
    ],
    "multi-agent-mcp": [
        _v('eur8dUO9mvE', 'What is MCP? Integrate AI Agents with Databases & APIs', 'IBM Technology'),
        _v('_d0duu3dED4', 'Why Everyone’s Talking About MCP?', 'ByteByteGo'),
        _v('sWH0T4Zez6I', 'Multi Agent Systems Explained: How AI Agents & LLMs Work Together', 'IBM Technology'),
    ],
    "kickoff": [
        _v('OjOcpf3eVas', 'How to prepare DSA for Placements ? Placement Series - Ep-1', 'take U forward'),
        _v('plG_kKIBD1k', 'System Design Roadmap. Special thanks to @gkcs for helping with this one ♥️', 'take U forward'),
        _v('TzcB8hKsjj0', 'Problem Solving Skills for LeetCode', 'NeetCode'),
    ],
    "resume-presence": [
        _v('G563FwjzjcQ', 'How To Make A Perfect Resume | For FAANG And Other Product Based Companies', 'take U forward'),
        _v('Cq_G2kk15U0', 'How to approach people at Linkedin | How to build connections | Whom to message for referrals', 'take U forward'),
        _v('LX00L2gDoow', 'No Internship in Your Resume ? | Placement Series Ep. 2', 'take U forward'),
    ],
    "behavioral-star": [
        _v('d2AnPgnCNZM', 'The STAR Framework: Nail Your Interview', 'Aced (formerly Exponent)'),
        _v('T25I2FQ9Mok', 'Top 10 Behavioral Software Engineering Interview Questions', 'Aced (formerly Exponent)'),
        _v('CIsbTsBIr-g', 'Answering Behavioral Interview Questions Is Shockingly Simple (With STAR)', 'Chris Morrison'),
    ],
    "mock-dsa-1": [
        _v('46dZH7LDbf8', 'Mock Google Coding Interview with a Meta Intern', 'NeetCode'),
        _v('rw4s4M3hFfs', 'Google Coding Interview With A Normal Software Engineer', 'Clément Mihailescu'),
        _v('Ti5vfu9arXQ', 'How to solve a Google coding interview question', 'Life at Google'),
    ],
    "behavioral-mastery": [
        _v('6p1m2nCE7jE', 'Amazon Behavioral Interview Questions | Leadership Principles Explained', 'Aced (formerly Exponent)'),
        _v('c3TE7h9gA4g', 'Senior FAANG Engineer Behavioral Mock Interview | With Analysis', 'Aced (formerly Exponent)'),
        _v('k1oS6NUZkMk', 'Behavioural Interview Questions: Conflict with your Manager', 'Gaurav Sen'),
    ],
    "mock-interviews": [
        _v('SgWb6tWx3S8', 'System Design Mock Interview: Design a Rate Limiter (with Meta Engineering Manager)', 'Aced (formerly Exponent)'),
        _v('MRx40JVmmF4', 'Mock Low Level System Design Interview with Qualcomm Sr. Engineer - Design Meeting Scheduler', 'Concept && Coding - by Shrayansh'),
        _v('QpLy0_c_RXk', 'UPI System Design Mock Interview with Gaurav Sen & @sudocode', 'Gaurav Sen'),
    ],
    "company-prep": [
        _v('x1X0Ng2kmJU', 'Google Software Engineer Interview Process', 'Aced (formerly Exponent)'),
        _v('I_uadP83Wwc', 'The Amazon Leadership Principles Interview', 'Aced (formerly Exponent)'),
        _v('GAuI71n71Uc', 'How to get an internship at Amazon | Internship Interview Experience | Where to prepare from', 'take U forward'),
    ],
    "final-revision": [
        _v('BTjxUS_PylA', '8 Most Important System Design Concepts You Should Know', 'ByteByteGo'),
        _v('L9TfZdODuFQ', 'How to Answer System Design Interview Questions (Complete Guide)', 'Aced (formerly Exponent)'),
        _v('Hz_NlUwLMxQ', 'How to Answer "Tell Me About Yourself" in a Job Interview (Answering Tips and Tricks)', 'Aced (formerly Exponent)'),
    ],
    "python-basics": [
        _v('ZDa-Z5JzLYM', 'Python OOP Tutorial 1: Classes and Instances', 'Corey Schafer'),
        _v('BJ-VvGyQxho', 'Python OOP Tutorial 2: Class Variables', 'Corey Schafer'),
        _v('CvQ7e6yUtnw', 'This Is Why Python Data Classes Are Awesome', 'ArjanCodes'),
    ],
    "python-collections": [
        _v('W8KRzm-HUcc', 'Python Tutorial for Beginners 4: Lists, Tuples, and Sets', 'Corey Schafer'),
        _v('daefaLgNkw0', 'Python Tutorial for Beginners 5: Dictionaries - Working with Key-Value Pairs', 'Corey Schafer'),
        _v('GfxJYp9_nJA', 'Python Tutorial: Namedtuple - When and why should you use namedtuples?', 'Corey Schafer'),
    ],
    "python-iteration": [
        _v('jTYiNjvnHZY', 'Python Tutorial: Iterators and Iterables - What Are They and How Do They Work?', 'Corey Schafer'),
        _v('bD05uGo_sVI', 'Python Tutorial: Generators - How to use them and the benefits you receive', 'Corey Schafer'),
        _v('0oBLMwHdZ2Y', 'The REAL Reason You Should Use Type Hints in Python', 'ArjanCodes'),
    ],
    "python-errors": [
        _v('NIWwJbo-9_8', 'Python Tutorial: Using Try/Except Blocks for Error Handling', 'Corey Schafer'),
        _v('-aKFBoZpiqA', 'Python Tutorial: Context Managers - Efficiently Managing Resources', 'Corey Schafer'),
        _v('14z_Tf3p2Mw', 'Building A Custom Context Manager In Python: A Closer Look', 'ArjanCodes'),
    ],
    "python-concurrency": [
        _v('IEEhzQoKtQU', 'Python Threading Tutorial: Run Code Concurrently Using the Threading Module', 'Corey Schafer'),
        _v('fKl2JW_qrso', 'Python Multiprocessing Tutorial: Run Code in Parallel Using the Multiprocessing Module', 'Corey Schafer'),
        _v('X7vBbelRXn0', 'Unlocking your CPU cores in Python (multiprocessing)', 'mCoding'),
    ],
    "python-async": [
        _v('oAkLSJNr5zY', 'Python Tutorial: AsyncIO - Complete Guide to Asynchronous Programming with Animations', 'Corey Schafer'),
        _v('RIVcqT2OGPA', 'Asyncio Finally Explained: What the Event Loop Really Does', 'ArjanCodes'),
        _v('ftmdDlwMwwQ', 'Intro to async Python | Writing a Web Crawler', 'mCoding'),
    ],
    "python-runtime": [
        _v('F5XRVPioUI8', 'How Memory Is Managed In Python? | Garbage Collector & Reference Counting | Python Interview Ques- 4', 'NitMan Talks'),
        _v('Iwf17zsDAnY', 'Python __slots__ and object layout explained', 'mCoding'),
        _v('Dbh-fM0_dUs', 'Memory Management: Rust vs. C vs. Python', 'ArjanCodes'),
    ],
    "python-revision": [
        _v('FsAPt_9Bf3U', 'Python Tutorial: Decorators - Dynamically Alter The Functionality Of Your Functions', 'Corey Schafer'),
        _v('3dt4OGnU5sM', 'Python Tutorial: Comprehensions - How they work and why you should be using them', 'Corey Schafer'),
        _v('p65AHm9MX80', 'Python Algorithms for Interviews', 'freeCodeCamp.org'),
    ],
    "django-core": [
        _v('UmljXZIypDc', 'Python Django Tutorial: Full-Featured Web App Part 1 - Getting Started', 'Corey Schafer'),
        _v('obRENgwHS7A', 'Django URLs - Named URLS, url template-tag, Reversing URLs, URL namespaces, & get_absolute_url()', 'BugBytes'),
        _v('DDIP-icVpA8', 'Django - Generic & Class-Based Views! (an alternative to functions)', 'BugBytes'),
    ],
    "django-rest": [
        _v('BMym71Dwox0', 'Django REST Framework - Serializers & Response objects | Browsable API', 'BugBytes'),
        _v('TVFCU0w65Ak', 'Django REST Framework - APIView class', 'BugBytes'),
        _v('tujhGdn1EMI', 'Django REST Framework Course – Build Web APIs with Python', 'freeCodeCamp.org'),
    ],
    "django-orm": [
        _v('t7diJPGxCGo', 'Django ORM Deep Dive - Models, Migrations and Admin UI Integration', 'BugBytes'),
        _v('a3dTy8RO5Ho', 'Django Query Optimization / select_related & prefetch_related / django-debug-toolbar / N+1 Problem', 'BugBytes'),
        _v('L8k8Ukw1P6U', 'Django Database Transactions / atomic() function', 'BugBytes'),
    ],
    "django-auth": [
        _v('rx5IV_4Iuog', 'Django REST Framework - Permissions and Testing Permissions', 'BugBytes'),
        _v('3aVqWaLjqS4', 'Python Django Tutorial: Full-Featured Web App Part 7 - Login and Logout System', 'Corey Schafer'),
        _v('fyTxwIa-1U0', 'Session Vs JWT: The Differences You May Not Know!', 'ByteByteGo'),
    ],
    "django-testing": [
        _v('sRluxnmZ-H8', 'Testing APIs with Django REST Framework', 'BugBytes'),
        _v('pdatgYDXmSE', 'Re-Write Django tests with pytest | pytest fixtures & test functions', 'BugBytes'),
        _v('6tNS--WetLI', 'Python Tutorial: Unit Testing Your Code with the unittest Module', 'Corey Schafer'),
    ],
    "django-project": [
        _v('-s7e_Fy6NRU', 'Python Django Tutorial: Full-Featured Web App Part 10 - Create, Update, and Delete Posts', 'Corey Schafer'),
        _v('acOktTcTVEQ', 'Python Django Tutorial: Full-Featured Web App Part 11 - Pagination', 'Corey Schafer'),
        _v('F5mRW0jo-U4', 'Python Django Web Framework - Full Course for Beginners', 'freeCodeCamp.org'),
    ],
    "django-revision": [
        _v('aHC3uTkT9r8', 'Python Django Tutorial: Full-Featured Web App Part 5 - Database and Migrations', 'Corey Schafer'),
        _v('--ddZc39wVQ', 'Writing Django Middleware (with tests!) | HTMX middleware', 'BugBytes'),
        _v('0roB7wZMLqI', 'Django Crash Course – Python Web Framework', 'freeCodeCamp.org'),
    ],
    "django-services": [
        _v('lTAcCNbJ7KE', 'What Are Microservices Really All About? (And When Not To Use It)', 'ByteByteGo'),
        _v('E6HPMk0bKPY', 'Celery tasks with Django REST Framework!', 'BugBytes'),
        _v('xBl-qiAFrzg', 'Django - select_for_update() function / Locking Database Rows', 'BugBytes'),
    ],
    "java-fundamentals": [
        _v('s7UgQ7_1KQY', '#23 JDK JRE JVM in Java', 'Telusko'),
        _v('BSVKUk58K6U', 'OOP 1 | Introduction & Concepts - Classes, Objects, Constructors, Keywords', 'Kunal Kushwaha'),
        _v('AoUVdLWLFQw', '.equals() vs. == in Java - The Real Difference', 'Coding with John'),
    ],
    "java-collections": [
        _v('5dscMs2hnDI', 'LinkedList vs ArrayList in Java Tutorial - Which Should You Use?', 'Coding with John'),
        _v('H62Jfv1DJlU', 'Map and HashMap in Java - Full Tutorial', 'Coding with John'),
        _v('AsAymWn7D40', '12. Hashmap Internal Implementation in java (Hindi) | Implementing your HashMap in Java', 'Concept && Coding - by Shrayansh'),
    ],
    "java-generics-streams": [
        _v('K1iu1kXkVoA', 'Generics In Java - Full Simple Tutorial', 'Coding with John'),
        _v('tj5sLSFjVj4', 'Lambda Expressions in Java - Full Simple Tutorial', 'Coding with John'),
        _v('tklkyVa7KZo', 'Stream API in Java', 'Telusko'),
    ],
    "java-exceptions-strings": [
        _v('bCPClyGsVhc', "Checked vs. Unchecked Exceptions in Java Tutorial - What's The Difference?", 'Coding with John'),
        _v('Bj9Mx_Lx3q4', "Java Strings are Immutable - Here's What That Actually Means", 'Coding with John'),
        _v('gJ9DYC-jswo', "Records In Java - Full Tutorial - The Best New Java Feature You're Not Using", 'Coding with John'),
    ],
    "java-concurrency-1": [
        _v('mTGdtC9f4EU', 'Java Concurrency and Multithreading - Introduction', 'Jakob Jenkov'),
        _v('LCSqZyjBwWA', 'The Java Memory Model - The Basics', 'Jakob Jenkov'),
        _v('yg_UPwSD3-U', 'Volatile Keyword in Java - What Does It Actually Do?', 'Coding with John'),
    ],
    "java-concurrency-2": [
        _v('6Oo-9Can3H8', 'Java ExecutorService - Part 1 - Introduction', 'Defog Tech'),
        _v('ImtZgX1nmr8', 'Introduction to CompletableFuture in Java 8', 'Defog Tech'),
        _v('gqs6IjSqYVA', 'Java Virtual Threads Explained in 9 Minutes', 'Coding with John'),
    ],
    "jvm-gc": [
        _v('vz6vSZRuS2M', '9. Java Memory Management and Garbage Collection in Depth', 'Concept && Coding - by Shrayansh'),
        _v('2AZ0KKeXJSo', 'Choose the best Garbage Collector in Java', 'Defog Tech'),
        _v('_GK3WoFFKUE', '#26 Stack And Heap in Java', 'Telusko'),
    ],
    "java-revision-1": [
        _v('rFKfckOy754', 'Nailing your Java Interview', 'Coding with John'),
        _v('oAp4GYprVHM', 'Interview Question | Comparable vs Comparator in Java', 'Telusko'),
        _v('rgHZa7-Dibg', 'OOP 5 | Abstract Classes, Interfaces, Annotations', 'Kunal Kushwaha'),
    ],
    "spring-core": [
        _v('Zxwq3aW9ctU', '#1 What is Spring Framework?', 'Telusko'),
        _v('5cRaQqQb14Q', '#4 IoC and DI in Spring', 'Telusko'),
        _v('TMX1kQ4W4hI', 'Introduction to Spring boot | Its Advantage over Spring MVC and Servlets based Web applications', 'Concept && Coding - by Shrayansh'),
    ],
    "spring-boot-rest": [
        _v('UgX5lgv4uVM', 'Spring Boot Tutorial for Beginners - Crash Course using Spring Boot 3', 'Dan Vega'),
        _v('qVTAB8Z2VmA', 'What is REST API? | Web Service', 'Telusko'),
        _v('59twysAveKI', 'Spring Boot 4 Tutorial - Learn Spring Boot in 30 Minutes', 'Amigoscode'),
    ],
    "spring-data-jpa": [
        _v('GkkcZXF-mD8', '#17 Spring Data JPA', 'Telusko'),
        _v('dO7sU8U_rAU', 'What Does Spring Data JPA Do?', 'Amigoscode'),
        _v('WZLTwbeENGs', 'Spring Boot Quick Start 26 - What is JPA', 'Java Brains'),
    ],
    "spring-security": [
        _v('I0poT4UxFxE', 'Five Spring Security Concepts - Authentication vs authorization - Java Brains Brain Bytes', 'Java Brains'),
        _v('h-9vhFeM3MY', 'Spring Security Architecture Explained', 'Amigoscode'),
        _v('KxqlJblhzfI', 'Spring Boot 3 + Spring Security 6 - JWT Authentication and Authorisation [NEW] [2023]', 'Amigoscode'),
    ],
    "spring-testing-docker": [
        _v('eILy4p99ac8', 'What is JUnit? | Why Mockito?', 'Telusko'),
        _v('erp-7MCK5BU', 'Spring Boot Testcontainers - Integration Testing made easy!', 'Dan Vega'),
        _v('lpKwgOpxpqg', 'Docker for Java Developers', 'Telusko'),
    ],
    "spring-project": [
        _v('-Fe0zk-F4OA', 'Spring Framework and Spring Boot Tutorial with Project', 'Telusko'),
        _v('aS0t9HTO5V4', 'Spring Boot Tutorial with Project | Java Development Course', 'Kunal Kushwaha'),
        _v('Cw0J6jYJtzw', 'Spring Boot Tutorial for Beginners | Full Course 2025', 'Amigoscode'),
    ],
    "java-spring-revision": [
        _v('ZURnrDZDj0U', 'Top 80+ Spring boot Interview Questions and Answers in 60 min | 2026 | Code Decode', 'Code Decode'),
        _v('Dw4NyiDiXDQ', 'Master Spring Boot Interviews — 50 Questions in One Shot !', 'The Curious Coder'),
        _v('6sgjRygYVJk', 'Top 7 Spring Boot Starters You Should Know in 2024 - Java Brains', 'Java Brains'),
    ],
    "microservices": [
        _v('o36vWQCRrp0', 'Top 25 Microservice Interview Questions Answered - Java Brains', 'Java Brains'),
        _v('3WqDbU_Xnu4', 'What are Microservices?', 'Telusko'),
        _v('dkgxvnk8cWw', 'API GATEWAY and Microservices Architecture | How API Gateway act as a Single Entry Point?', 'Concept && Coding - by Shrayansh'),
    ],
}


def for_topic(slug: str | None) -> list[dict]:
    return VIDEOS.get(slug or "", [])
