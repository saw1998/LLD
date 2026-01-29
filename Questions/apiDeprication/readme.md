┌─────────────────────────────────────────────────────────────────────────────┐
│                    API VERSIONING STRATEGIES                                 │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  1. URL PATH VERSIONING (Most Common)                                        │
│     GET /api/v1/users                                                        │
│     GET /api/v2/users                                                        │
│     ✅ Pros: Clear, cacheable, easy to understand                            │
│     ❌ Cons: URL pollution, harder to sunset                                 │
│                                                                              │
│  2. HEADER VERSIONING                                                        │
│     GET /api/users                                                           │
│     Headers: X-API-Version: 2  OR  Accept: application/vnd.api.v2+json       │
│     ✅ Pros: Clean URLs, follows REST principles                             │
│     ❌ Cons: Hidden, harder to test/debug                                    │
│                                                                              │
│  3. QUERY PARAMETER VERSIONING                                               │
│     GET /api/users?version=2                                                 │
│     ✅ Pros: Easy to implement, optional                                     │
│     ❌ Cons: Can be forgotten, caching issues                                │
│                                                                              │
├─────────────────────────────────────────────────────────────────────────────┤
│                    BREAKING CHANGES STRATEGY                                 │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  PHASE 1: Announce deprecation (add Deprecation headers)                     │
│  PHASE 2: Run both versions in parallel (6-12 months)                        │
│  PHASE 3: Monitor v1 usage, notify remaining clients                         │
│  PHASE 4: Sunset old version (return 410 Gone)                               │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘