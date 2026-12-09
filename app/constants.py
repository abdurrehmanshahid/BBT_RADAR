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

# BBT Edu: education, careers and the training market. Blog material for students,
# parents and professionals (e.g. "Will AI take entry-level jobs?").
EDU_CATEGORIES = {
    "ai-and-jobs": [
        "entry-level", "entry level", "junior developer", "junior developers", "junior roles",
        "future of work", "job market", "jobs report", "layoffs", "job losses", "jobs at risk",
        "replace jobs", "ai jobs", "unemployment", "graduates", "hiring freeze", "workforce",
        "white-collar", "career", "careers",
    ],
    "skills-and-reskilling": [
        "reskilling", "upskilling", "digital skills", "ai skills", "ai literacy", "skills training",
        "freelancers", "freelancing", "career change", "employability", "skills-based hiring",
    ],
    "education-trends": [
        "higher education", "university", "universities", "students", "teachers", "classroom",
        "schools", "online learning", "continuing education", "executive education", "short courses",
        "ai in education", "ai for teachers", "kids coding", "stem", "robotics", "admissions",
    ],
    "edtech-market": [
        "edtech", "coursera", "udemy", "edx", "duolingo", "online course", "online courses", "mooc",
        "learning platform", "2u", "pluralsight", "codecademy",
    ],
    "training-market-pakistan": [
        "navttc", "pseb", "psda", "digiskills", "lums", "nust", "fast nuces", "pny trainings",
        "al-nafi", "saylani", "it training", "training institute", "skills programme",
        "skills program", "tevta", "hec", "moitt", "ministry of it", "ministry of information technology",
        "ignite", "national incubation center", "national incubation centre", "pitb", "kpitb", "pita",
        "e-rozgar", "piaic", "bano qabil", "skills development", "tech skills", "it skills",
        "skill development", "certified", "scholarships", "internship", "internships",
    ],
    "global-skilling": [
        "microcredential", "microcredentials", "certification", "certifications", "aws training",
        "aws skill builder", "grow with google", "google career certificates", "skilling",
        "harvardx", "mitx", "cs50", "open learning", "free ai training", "free training",
        "ai academy", "workforce training",
    ],
}

# BBT Tech: AI and technology news worth a short news post or commentary.
TECH_CATEGORIES = {
    "ai-news": [
        "openai", "anthropic", "gemini", "chatgpt", "claude", "llama", "mistral", "deepseek",
        "copilot", "ai model", "ai models", "frontier model", "generative ai", "ai agent",
        "ai agents", "large language model", "llm", "llms", "artificial intelligence",
    ],
    "big-tech": ["google", "microsoft", "apple", "meta", "amazon", "nvidia", "samsung", "tiktok"],
    "ai-policy-safety": [
        "ai regulation", "ai act", "ai safety", "ai policy", "copyright", "deepfake", "deepfakes",
        "ai ethics", "lawsuit", "sues",
    ],
    "chips-and-infrastructure": ["chips", "chip", "gpu", "gpus", "data center", "data centers", "semiconductor", "quantum", "post-quantum"],
    "pakistan-tech": ["pakistan", "pakistani", "pta", "moitt", "ignite", "5g", "it exports", "telecom"],
    "security-news": ["cyberattack", "data breach", "ransomware", "malware", "hackers", "phishing", "spyware"],
    "startups-funding": ["funding round", "seed round", "series a", "series b", "series c", "acquisition", "acquires", "ipo", "valuation", "unicorn"],
}

EDU_INTENT = [
    "will ai", "future of", "what employers", "report", "survey", "study", "research",
    "data shows", "explained", "why", "how ai",
]
TECH_INTENT = [
    "launches", "launched", "announces", "announced", "unveils", "released", "rolls out",
    "rolling out", "introduces", "debuts", "update",
]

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
        "best phones", "best smartphones", "phones under", "phone under", "mobile phones under",
        "price and specs", "specs and price", "launch date in pakistan",
        "learning deals", "course deals", "black friday",
    ],
    "Gambling or spam content": [
        "casino", "casinos", "sportsbook", "free spins", "online slots", "punters", "kasino",
        "kasinu", "apuestas",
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
    **{key: key.replace("-", " ").title() for key in EDU_CATEGORIES},
    **{key: key.replace("-", " ").title() for key in TECH_CATEGORIES},
}

SIGNALS = ("build", "learn", "edu", "tech")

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
    ("#AIandJobs", "entry-level"),
    ("#FutureOfWork", "future of work"),
    ("#EdTech", "edtech"),
    ("#PakistanTech", "pakistan"),
]
