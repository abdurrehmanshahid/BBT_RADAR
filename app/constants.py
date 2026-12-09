BUILD_CATEGORIES = {
    "ai-automation": [
        "ai agent", "ai agents", "agentic", "agentic ai", "agent framework",
        "multi-agent", "tool calling", "function calling", "model context protocol",
        "mcp", "agent2agent", "a2a", "automation", "orchestration", "copilot",
        "ocr", "rag", "retrieval augmented generation", "computer vision",
    ],
    "saas-product": ["saas", "vertical saas", "product launch", "startup"],
    "workflow-systems": ["workflow", "approval", "document processing", "invoice"],
    "enterprise-software": ["enterprise software", "erp", "crm", "microsoft 365"],
    "cloud-devops": ["cloud", "devops", "mlops", "kubernetes", "docker", "aws", "azure"],
    "cybersecurity": ["cybersecurity", "security", "vulnerability", "zero trust", "identity"],
    "edtech-products": ["edtech", "learning management system"],
    "ecommerce-systems": ["e-commerce", "ecommerce", "warehouse", "logistics"],
    "open-source-tools": [
        "open source", "developer platform", "github repository", "framework",
        "langgraph", "semantic kernel", "smolagents", "agents sdk",
    ],
    "data-analytics": ["data pipeline", "analytics", "data engineering"],
    "digital-transformation": ["digital transformation", "cloud migration"],
    "market-demand": ["market demand", "investment", "adoption", "skills gap"],
    "partnerships-rfps": ["partnership", "request for proposal", "rfp", "grant"],
}

LEARN_CATEGORIES = {
    "ai-development": [
        "ai development", "machine learning", "generative ai", "llm", "small language model",
        "rag", "ai agent", "ai agents", "agentic", "agent framework", "tool calling",
        "model context protocol", "mcp", "langgraph", "semantic kernel", "smolagents",
    ],
    "web-development": ["fastapi", "django", "react", "next.js", "web development", "flutter"],
    "cloud-devops-learning": ["kubernetes", "docker", "cloud lab", "devops", "aws", "azure"],
    "cybersecurity-labs": ["security testing", "penetration testing", "cybersecurity lab"],
    "ecommerce-learning": ["e-commerce technology", "ecommerce"],
    "marketing-technology": ["marketing automation", "seo technology"],
    "certifications": ["certification", "exam", "learning path", "credential", "credentials"],
    "curriculum": ["curriculum", "lesson plan", "assessment", "technical education"],
    "student-projects": ["student project", "capstone", "project based", "game-based", "coding exercise"],
    "trainer-resources": ["trainer", "instructor", "workshop", "teaching", "teach"],
    "tech-education-business": ["bootcamp", "short course", "training institute", "microcredential"],
    "talent-demand": ["hiring demand", "skills gap", "apprenticeship", "career skills"],
}

LEARN_INTENT = [
    "tutorial", "how to", "step by step", "hands-on", "lab", "workshop", "course",
    "guide", "walkthrough", "documentation", "code example", "sample project", "exercise",
]
BUILD_INTENT = [
    "case study", "implementation", "architecture", "open source", "launch", "released",
    "integration", "api", "workflow", "automation", "automating", "orchestration",
    "tool calling", "agent", "enterprise adoption", "market demand",
]
GEOGRAPHY = [
    "pakistan", "lahore", "karachi", "islamabad", "gcc", "saudi arabia", "uae", "qatar",
    "oman", "bahrain", "kuwait", "middle east", "united kingdom", "sme", "public sector",
]
NEGATIVE_PHRASES = {
    "Gadget or mobile-phone shopping content": [
        "phone review", "smartphone review", "best phone", "mobile price", "price in pakistan",
        "iphone review", "samsung galaxy review", "unboxing", "camera comparison", "battery test",
        "headphones review", "earbuds review", "smartwatch review", "television review",
    ],
    "Affiliate or deal content": [
        "laptop deal", "coupon", "discount code", "affiliate link", "buy now", "buying guide",
        "deal of the day", "shop now", "add to cart",
    ],
    "Celebrity or entertainment content": [
        "celebrity", "actor", "actress", "singer", "movie", "film trailer", "box office",
        "relationship rumor", "viral video", "playstation", "xbox", "gaming console",
    ],
    "Cryptocurrency speculation": ["crypto price prediction", "bitcoin price today", "bitcoin price prediction"],
}
CATEGORY_LABELS = {
    **{key: key.replace("-", " ").title() for key in BUILD_CATEGORIES},
    **{key: key.replace("-", " ").title() for key in LEARN_CATEGORIES},
}

COMMON_HASHTAGS = [
    ("#AIAgents", "ai agents"),
    ("#AgenticAI", "agentic ai"),
    ("#Automation", "automation"),
    ("#MCP", "mcp"),
    ("#ToolCalling", "tool calling"),
    ("#RAG", "rag"),
    ("#OpenSource", "open source"),
    ("#Cybersecurity", "cybersecurity"),
    ("#Cloud", "cloud"),
    ("#DevOps", "devops"),
    ("#FastAPI", "fastapi"),
    ("#Tutorial", "tutorial"),
    ("#SkillsDemand", "skills gap"),
]
