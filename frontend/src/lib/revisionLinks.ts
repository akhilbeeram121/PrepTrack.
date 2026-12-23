export type BankFilter = {
  /** Existing roadmap topic slug in the question bank (only when it matches actual data). */
  topic?: string;
  /** Real searchable title, topic, or LeetCode tag substring (normalized). */
  q?: string;
};

/** Normalize hyphens, plural forms and parenthetical descriptions for fallback matching. */
export function normalizePatternLabel(label: string): string {
  return label
    .replace(/\([^)]*\)/g, " ")
    .replace(/[-–—]/g, " ")
    .replace(/\s+/g, " ")
    .trim();
}

/**
 * Exact topic-level mapping for all 17 Quick Revision topics.
 * Uses a `topic` slug only when the bank has a direct matching roadmap topic;
 * otherwise uses the real searchable tag/term (`q`).
 */
export const TOPIC_FILTERS: Record<string, BankFilter> = {
  Array: { topic: "arrays-hashing" },
  Strings: { q: "String" },
  "Binary Search": { topic: "binary-search" },
  Stack: { topic: "stack-monotonic" },
  Queue: { q: "Queue" },
  Recursion: { topic: "backtracking" },
  "Linked List": { topic: "linked-list" },
  "Double Linked List": { q: "Doubly-Linked List" },
  HashMap: { q: "Hash Table" },
  "Binary Tree": { topic: "binary-trees" },
  Graph: { topic: "graphs-traversal" },
  Heap: { topic: "heaps" },
  Backtracking: { q: "Backtracking" },
  Greedy: { topic: "intervals-greedy" },
  "Dynamic Programming": { q: "Dynamic Programming" },
  Trie: { topic: "bst-tries", q: "Trie" },
  "Bit Manipulation": { q: "Bit Manipulation" },
};

/**
 * Explicit mapping for all 68 Quick Revision patterns (`"${topicName}::${patternName}"`)
 * to the question bank's real searchable tags, titles, or topic slugs.
 * Parent topic filters are kept ONLY when they match actual bank data for that pattern.
 */
export const PATTERN_FILTERS: Record<string, BankFilter> = {
  // 1. Array (4)
  "Array::Two-Pointer": { q: "Two Pointer" },
  "Array::Sliding Window": { topic: "sliding-window" },
  "Array::Prefix Sum": { q: "Prefix Sum" },
  "Array::Kadane’s Algorithm": { q: "Maximum Subarray" },

  // 2. Strings (2)
  "Strings::Two-Pointer (Palindrome)": { q: "Two Pointer" },
  "Strings::Sliding Window (String)": { topic: "sliding-window", q: "String" },

  // 3. Binary Search (4)
  "Binary Search::Classic Binary Search": { topic: "binary-search" },
  "Binary Search::Lower / Upper Bound": { topic: "binary-search", q: "Binary Search" },
  "Binary Search::Binary Search on Answers": { topic: "binary-search", q: "Binary Search" },
  "Binary Search::Search in 2D Matrix": { topic: "binary-search", q: "Matrix" },

  // 4. Stack (7)
  "Stack::Monotonic Stack": { q: "Monotonic Stack" },
  "Stack::Expression Evaluation": { topic: "stack-monotonic", q: "Calculator" },
  "Stack::Stack Simulation / Undo Operation": { topic: "stack-monotonic", q: "Simulation" },
  "Stack::Parenthesis & Scoring": { q: "Bracket Sequences" },
  "Stack::Stack-Based Design": { topic: "stack-monotonic", q: "Design" },
  "Stack::Stack + Greedy": { topic: "stack-monotonic", q: "Greedy" },
  "Stack::Recursive Stack": { topic: "stack-monotonic", q: "Recursion" },

  // 5. Queue (2)
  "Queue::Queue Implementation & Circular Queue": { q: "Queue" },
  "Queue::Queue Simulation / FIFO Processing": { q: "Queue" },

  // 6. Recursion (5)
  "Recursion::Linear Recursion": { q: "Recursion" },
  "Recursion::Non-Linear Recursion": { q: "Recursion" },
  "Recursion::Divide & Conquer": { q: "Divide and Conquer" },
  "Recursion::Recursion on LinkedList/Stack": { topic: "linked-list", q: "Recursion" },
  "Recursion::Subsequences": { q: "Subsequence" },

  // 7. Linked List (5)
  "Linked List::Basic Operations": { topic: "linked-list" },
  "Linked List::Fast and Slow Pointers": { topic: "linked-list", q: "Two Pointer" },
  "Linked List::Reversal Pattern": { topic: "linked-list", q: "Reverse" },
  "Linked List::Merge / Sort": { topic: "linked-list", q: "Merge" },
  "Linked List::LinkedList with Stack/HashMap": { topic: "linked-list", q: "Hash Table" },

  // 8. Double Linked List (2)
  "Double Linked List::Basic DLL Operations": { q: "Doubly-Linked List" },
  "Double Linked List::Merge / Sort / Reorder": { q: "Doubly-Linked List" },

  // 9. HashMap (2)
  "HashMap::Frequency Map / Counting": { q: "Counting" },
  "HashMap::Prefix-Sum with Map": { q: "Prefix Sum" },

  // 10. Binary Tree (5)
  "Binary Tree::DFS Traversals": { topic: "binary-trees", q: "Depth-First Search" },
  "Binary Tree::BFS / Level-Order": { topic: "binary-trees", q: "Breadth-First Search" },
  "Binary Tree::Lowest Common Ancestor": { q: "Lowest Common Ancestor" },
  "Binary Tree::Serialization / Construction": { topic: "binary-trees", q: "Serialize" },
  "Binary Tree::BST": { q: "Binary Search Tree" },

  // 11. Graph (7)
  "Graph::BFS Pattern": { topic: "graphs-traversal", q: "Breadth-First Search" },
  "Graph::DFS (Connectivity)": { topic: "graphs-traversal", q: "Depth-First Search" },
  "Graph::Topological Sort": { q: "Topological Sort" },
  "Graph::MST / Union-Find": { q: "Union-Find" },
  "Graph::Dijkstra (Weighted)": { q: "Dijkstra" },
  "Graph::Bellman-Ford": { q: "Bellman" },
  "Graph::Floyd-Warshall": { q: "Warshall" },

  // 12. Heap (4)
  "Heap::Implementation of Heap": { q: "Heap (Priority Queue)" },
  "Heap::Top-K Elements": { q: "Heap (Priority Queue)" },
  "Heap::Merge K Sorted": { topic: "heaps", q: "Merge" },
  "Heap::Huffman pattern": { q: "Heap (Priority Queue)" },

  // 13. Backtracking (4)
  "Backtracking::Choice-Based Backtracking": { q: "Backtracking" },
  "Backtracking::Constraint-Based Backtracking": { q: "Backtracking" },
  "Backtracking::Grid / Path Backtracking": { topic: "backtracking", q: "Matrix" },
  "Backtracking::Decision Tree / Sequence Generation": { q: "Backtracking" },

  // 14. Greedy (2)
  "Greedy::Intervals & Reach": { topic: "intervals-greedy", q: "Interval" },
  "Greedy::Sorting / Local Choice": { topic: "intervals-greedy", q: "Sorting" },

  // 15. Dynamic Programming (7)
  "Dynamic Programming::1D / Linear DP": { topic: "dp-1d" },
  "Dynamic Programming::2D / Grid DP": { topic: "dp-2d" },
  "Dynamic Programming::DP on Strings": { q: "Longest Common Subsequence" },
  "Dynamic Programming::Knapsack / Subset Sum": { q: "Knapsack" },
  "Dynamic Programming::DP on Trees / DAGs": { q: "DP on Trees" },
  "Dynamic Programming::DP on Intervals": { topic: "dp-advanced", q: "Interval" },
  "Dynamic Programming::DP on Stocks": { q: "Stock" },

  // 16. Trie (3)
  "Trie::Basic Trie Operations": { topic: "bst-tries", q: "Trie" },
  "Trie::Word Break / Segmentation": { q: "Word Break" },
  "Trie::Bitwise Trie / XOR": { topic: "bst-tries", q: "XOR" },

  // 17. Bit Manipulation (3)
  "Bit Manipulation::Basic Bit Operations": { q: "Bit Manipulation" },
  "Bit Manipulation::Subsets / Bitmask": { q: "Bitmask" },
  "Bit Manipulation::Advanced XOR": { q: "XOR" },
};

export function getFindMoreUrl(topicName: string, patternName?: string): string {
  const filter: BankFilter = patternName
    ? (PATTERN_FILTERS[`${topicName}::${patternName}`] ?? { q: normalizePatternLabel(patternName) })
    : (TOPIC_FILTERS[topicName] ?? { q: normalizePatternLabel(topicName) });

  const params = new URLSearchParams({ view: "topic" });
  if (filter.topic) params.set("topic", filter.topic);
  if (filter.q) params.set("q", filter.q);
  return `/questions?${params.toString()}`;
}
