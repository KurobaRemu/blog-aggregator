"""受控标签词表、别名与归一。

全仓标签的唯一真相源。匹配顺序：

1. 空白折叠 + 大小写不敏感，命中标准标签；
2. 同样折叠后命中 ``TAG_ALIASES``；
3. 再去掉空格、连字符、下划线和点号后，唯一命中标准标签或别名。
"""

from __future__ import annotations

import re
from collections.abc import Iterable

CANONICAL_GROUPS: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "后端与架构",
        (
            "分布式系统",
            "微服务",
            "事件驱动",
            "API设计",
            "系统设计",
            "缓存",
            "并发编程",
            "实时通信",
        ),
    ),
    (
        "数据与存储",
        (
            "数据库",
            "PostgreSQL",
            "MySQL",
            "SQL",
            "Redis",
            "数据工程",
            "流处理",
            "搜索与索引",
        ),
    ),
    (
        "基础设施与云原生",
        (
            "Kubernetes",
            "Docker",
            "AWS",
            "Serverless",
            "Linux",
            "网络与协议",
            "平台工程",
            "SRE",
        ),
    ),
    (
        "可观测性与性能",
        (
            "性能优化",
            "可观测性",
            "事故复盘",
            "调试",
            "容量与高可用",
        ),
    ),
    (
        "AI 与机器学习",
        (
            "AI工程",
            "AI Agent",
            "LLM",
            "机器学习",
            "推荐系统",
        ),
    ),
    (
        "编程语言与底层",
        (
            "Go",
            "Rust",
            "Python",
            "Java",
            "Ruby",
            "JavaScript",
            "TypeScript",
            "C/C++",
            "编译器与运行时",
            "类型系统",
            "函数式编程",
        ),
    ),
    (
        "前端与客户端",
        (
            "前端工程",
            "React",
            "CSS",
            "Web性能",
            "iOS",
            "Android",
        ),
    ),
    (
        "工程效能与安全",
        (
            "CI/CD",
            "测试工程",
            "构建与工具链",
            "Git",
            "软件工程",
            "安全",
            "权限与认证",
        ),
    ),
)

CANONICAL_TAGS: tuple[str, ...] = tuple(
    tag for _group, tags in CANONICAL_GROUPS for tag in tags
)
CANONICAL_TAG_SET: frozenset[str] = frozenset(CANONICAL_TAGS)

# 展示层英文名。规范 key 仍是 CANONICAL_TAGS；专有名词保持原写法。
TAG_LABELS_EN: dict[str, str] = {
    "分布式系统": "Distributed Systems",
    "微服务": "Microservices",
    "事件驱动": "Event-Driven",
    "API设计": "API Design",
    "系统设计": "System Design",
    "缓存": "Caching",
    "并发编程": "Concurrency",
    "实时通信": "Realtime",
    "数据库": "Databases",
    "PostgreSQL": "PostgreSQL",
    "MySQL": "MySQL",
    "SQL": "SQL",
    "Redis": "Redis",
    "数据工程": "Data Engineering",
    "流处理": "Stream Processing",
    "搜索与索引": "Search & Indexing",
    "Kubernetes": "Kubernetes",
    "Docker": "Docker",
    "AWS": "AWS",
    "Serverless": "Serverless",
    "Linux": "Linux",
    "网络与协议": "Networking",
    "平台工程": "Platform Engineering",
    "SRE": "SRE",
    "性能优化": "Performance",
    "可观测性": "Observability",
    "事故复盘": "Incident Review",
    "调试": "Debugging",
    "容量与高可用": "Capacity & HA",
    "AI工程": "AI Engineering",
    "AI Agent": "AI Agent",
    "LLM": "LLM",
    "机器学习": "Machine Learning",
    "推荐系统": "Recommendations",
    "Go": "Go",
    "Rust": "Rust",
    "Python": "Python",
    "Java": "Java",
    "Ruby": "Ruby",
    "JavaScript": "JavaScript",
    "TypeScript": "TypeScript",
    "C/C++": "C/C++",
    "编译器与运行时": "Compilers & Runtimes",
    "类型系统": "Type Systems",
    "函数式编程": "Functional Programming",
    "前端工程": "Frontend",
    "React": "React",
    "CSS": "CSS",
    "Web性能": "Web Performance",
    "iOS": "iOS",
    "Android": "Android",
    "CI/CD": "CI/CD",
    "测试工程": "Testing",
    "构建与工具链": "Build & Tooling",
    "Git": "Git",
    "软件工程": "Software Engineering",
    "安全": "Security",
    "权限与认证": "Auth & Access",
}

# 别名按目标分组。键是人类可读写法；查找时再做折叠。
_ALIASES_BY_TAG: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "分布式系统",
        (
            "distributed systems",
            "distributed system",
            "distributed computing",
            "分布式",
            "分布式架构",
        ),
    ),
    (
        "微服务",
        (
            "microservice",
            "microservices",
            "micro-service",
            "micro-services",
            "微服务架构",
            "服务化",
            "service mesh",
            "istio",
            "soa",
        ),
    ),
    (
        "事件驱动",
        (
            "event driven",
            "event-driven",
            "event driven architecture",
            "eda",
            "事件驱动架构",
            "消息队列",
            "消息中间件",
            "pub/sub",
            "pubsub",
            "pub sub",
            "rabbitmq",
            "nats",
            "message queue",
            "webhook",
            "webhooks",
        ),
    ),
    (
        "API设计",
        (
            "api",
            "apis",
            "api design",
            "api 设计",
            "rest",
            "restful",
            "rest api",
            "graphql",
            "grpc",
            "openapi",
            "protobuf",
            "protocol buffers",
            "sdk",
            "api gateway",
            "接口设计",
            "api集成",
            "api 集成",
        ),
    ),
    (
        "系统设计",
        (
            "system design",
            "architecture",
            "software architecture",
            "架构",
            "架构设计",
            "系统架构",
        ),
    ),
    (
        "缓存",
        (
            "cache",
            "caching",
            "caches",
            "memcached",
            "缓存系统",
            "缓存设计",
        ),
    ),
    (
        "并发编程",
        (
            "concurrency",
            "concurrent",
            "parallelism",
            "multithreading",
            "threading",
            "async",
            "asyncio",
            "并发",
            "并发控制",
            "多线程",
            "异步",
        ),
    ),
    (
        "实时通信",
        (
            "realtime",
            "real-time",
            "real time",
            "websocket",
            "websockets",
            "web socket",
            "webrtc",
            "pubnub",
            "sse",
            "server-sent events",
            "实时消息",
            "实时聊天",
            "实时通讯",
            "即时通讯",
            "实时系统",
        ),
    ),
    (
        "数据库",
        (
            "database",
            "databases",
            "db",
            "storage",
            "storage engine",
            "sqlite",
            "mongodb",
            "mongo",
            "cassandra",
            "dynamodb",
            "数据库内核",
            "存储引擎",
            "事务",
            "数据库迁移",
            "数据库设计",
        ),
    ),
    (
        "PostgreSQL",
        ("postgres", "pg"),
    ),
    (
        "MySQL",
        ("mariadb", "innodb"),
    ),
    (
        "SQL",
        ("structured query language",),
    ),
    (
        "Redis",
        ("redis cluster",),
    ),
    (
        "数据工程",
        (
            "data engineering",
            "data engineer",
            "etl",
            "elt",
            "dbt",
            "spark",
            "airflow",
            "hadoop",
            "snowflake",
            "bigquery",
            "data pipeline",
            "data warehouse",
            "data modeling",
            "analytics",
            "pandas",
            "数据分析",
            "数据可视化",
            "数据建模",
            "数据管道",
            "数仓",
            "gis",
            "地图瓦片",
            "矢量瓦片",
            "地图服务",
            "openmaptiles",
            "卫星影像",
        ),
    ),
    (
        "流处理",
        (
            "stream processing",
            "streaming",
            "kafka",
            "apache kafka",
            "flink",
            "apache flink",
            "kinesis",
            "pulsar",
            "流计算",
            "流式处理",
            "流式计算",
            "实时数据流",
            "实时数据",
        ),
    ),
    (
        "搜索与索引",
        (
            "search",
            "elasticsearch",
            "elastic search",
            "opensearch",
            "lucene",
            "solr",
            "indexing",
            "搜索",
            "搜索引擎",
            "全文检索",
            "索引",
        ),
    ),
    (
        "Kubernetes",
        ("k8s", "kube", "k3s", "helm", "kubectl"),
    ),
    (
        "Docker",
        (
            "dockerfile",
            "docker compose",
            "container",
            "containers",
            "containerd",
            "podman",
            "容器",
            "容器化",
        ),
    ),
    (
        "AWS",
        (
            "amazon web services",
            "ec2",
            "s3",
            "aws s3",
            "cloudformation",
        ),
    ),
    (
        "Serverless",
        (
            "aws lambda",
            "serverless framework",
            "cloud functions",
            "cloud function",
            "faas",
            "无服务器",
        ),
    ),
    (
        "Linux",
        (
            "linux kernel",
            "ebpf",
            "bpf",
            "unix",
            "posix",
            "systemd",
            "内核",
            "操作系统",
            "raspberry pi",
        ),
    ),
    (
        "网络与协议",
        (
            "networking",
            "network",
            "tcp",
            "tcp/ip",
            "http",
            "http/2",
            "http2",
            "http/3",
            "quic",
            "dns",
            "nginx",
            "envoy",
            "protocol",
            "protocols",
            "网络",
            "协议",
            "计算机网络",
            "网络协议",
            "cdn",
        ),
    ),
    (
        "平台工程",
        (
            "platform engineering",
            "devops",
            "dev ops",
            "infrastructure",
            "infra",
            "terraform",
            "pulumi",
            "ansible",
            "iac",
            "infrastructure as code",
            "gitops",
            "基础设施",
            "云原生",
            "cloud native",
            "iot",
            "arduino",
        ),
    ),
    (
        "SRE",
        (
            "site reliability",
            "site reliability engineering",
            "chaos engineering",
            "站点可靠性",
            "稳定性工程",
        ),
    ),
    (
        "性能优化",
        (
            "performance",
            "perf",
            "performance optimization",
            "profiling",
            "profiler",
            "latency",
            "性能",
            "性能调优",
        ),
    ),
    (
        "可观测性",
        (
            "observability",
            "o11y",
            "opentelemetry",
            "open telemetry",
            "otel",
            "prometheus",
            "grafana",
            "tracing",
            "distributed tracing",
            "logging",
            "metrics",
            "monitoring",
            "监控",
            "链路追踪",
            "可观测",
            "观测性",
        ),
    ),
    (
        "事故复盘",
        (
            "postmortem",
            "incident",
            "incidents",
            "incident response",
            "outage",
            "事故",
            "故障复盘",
            "复盘",
            "故障",
        ),
    ),
    (
        "调试",
        ("debugging", "debug", "debugger", "troubleshooting", "排障", "故障排查"),
    ),
    (
        "容量与高可用",
        (
            "high availability",
            "capacity planning",
            "scalability",
            "scaling",
            "load balancing",
            "rate limiting",
            "高可用",
            "容量规划",
            "弹性伸缩",
            "负载均衡",
            "限流",
            "容灾",
        ),
    ),
    (
        "AI工程",
        (
            "ai",
            "ai engineering",
            "ai 工程",
            "mlops",
            "llmops",
            "genai",
            "generative ai",
            "artificial intelligence",
            "rag",
            "retrieval augmented generation",
            "prompt engineering",
            "fine-tuning",
            "finetuning",
            "embedding",
            "embeddings",
            "vector database",
            "人工智能",
            "人工智能工程",
        ),
    ),
    (
        "AI Agent",
        (
            "ai agents",
            "ai-agent",
            "ai-agents",
            "agentic",
            "agentic ai",
            "llm agent",
            "llm agents",
            "multi-agent",
            "multiagent",
            "mcp",
            "tool calling",
            "function calling",
            "langchain",
            "智能体",
            "多智能体",
        ),
    ),
    (
        "LLM",
        (
            "llms",
            "large language model",
            "large language models",
            "gpt",
            "gpt-4",
            "gpt-3",
            "chatgpt",
            "大模型",
            "大语言模型",
            "语言模型",
        ),
    ),
    (
        "机器学习",
        (
            "machine learning",
            "deep learning",
            "ml",
            "neural network",
            "neural networks",
            "pytorch",
            "tensorflow",
            "nlp",
            "深度学习",
            "神经网络",
        ),
    ),
    (
        "推荐系统",
        (
            "recommendation",
            "recommendations",
            "recommender",
            "recommender system",
            "推荐",
            "推荐算法",
        ),
    ),
    ("Go", ("golang", "go lang", "goroutine", "goroutines")),
    ("Rust", ("rustlang",)),
    ("Python", ("python3", "cpython")),
    (
        "Java",
        ("jvm", "jdk", "spring", "spring boot", "springboot", "jooq"),
    ),
    (
        "Ruby",
        ("rails", "ruby on rails", "rubyonrails", "ror", "merb", "macruby"),
    ),
    (
        "JavaScript",
        (
            "js",
            "node",
            "node.js",
            "nodejs",
            "node js",
            "ecmascript",
            "deno",
            "bun",
        ),
    ),
    ("TypeScript", ("ts",)),
    ("C/C++", ("c++", "cpp", "cxx", "c plus plus")),
    (
        "编译器与运行时",
        (
            "compiler",
            "compilers",
            "runtime",
            "runtimes",
            "garbage collection",
            "gc",
            "jit",
            "llvm",
            "interpreter",
            "webassembly",
            "wasm",
            "编译器",
            "编译原理",
            "解释器",
            "运行时",
            "垃圾回收",
        ),
    ),
    (
        "类型系统",
        ("type system", "type systems", "typing", "静态类型"),
    ),
    (
        "函数式编程",
        (
            "functional programming",
            "functional",
            "haskell",
            "clojure",
            "ocaml",
            "elixir",
            "erlang",
            "lisp",
            "scheme",
            "scala",
            "f#",
            "函数式",
        ),
    ),
    (
        "前端工程",
        (
            "frontend",
            "front-end",
            "front end",
            "web development",
            "ui",
            "react native",
            "flutter",
            "dart",
            "vue",
            "vue.js",
            "vuejs",
            "angular",
            "angularjs",
            "svelte",
            "ember",
            "ember.js",
            "next.js",
            "nextjs",
            "design system",
            "accessibility",
            "a11y",
            "前端",
            "前端架构",
            "前端开发",
            "设计系统",
            "移动端",
            "mobile",
            "ux",
            "i18n",
        ),
    ),
    ("React", ("reactjs", "react.js", "react js")),
    ("CSS", ("css3", "sass", "scss", "less", "tailwind")),
    (
        "Web性能",
        (
            "web performance",
            "web perf",
            "webperf",
            "core web vitals",
            "web vitals",
            "前端性能",
            "前端性能优化",
        ),
    ),
    (
        "iOS",
        ("swift", "swiftui", "swift ui", "uikit", "objective-c", "objc"),
    ),
    ("Android", ("kotlin", "jetpack")),
    (
        "CI/CD",
        (
            "cicd",
            "ci cd",
            "continuous integration",
            "continuous delivery",
            "continuous deployment",
            "github actions",
            "gitlab ci",
            "jenkins",
            "持续集成",
            "持续交付",
            "持续部署",
            "ci",
        ),
    ),
    (
        "测试工程",
        (
            "testing",
            "test",
            "tests",
            "unit testing",
            "integration testing",
            "tdd",
            "qa",
            "e2e",
            "cypress",
            "playwright",
            "jest",
            "测试",
            "单元测试",
            "自动化测试",
            "测试自动化",
            "端到端测试",
        ),
    ),
    (
        "构建与工具链",
        (
            "build system",
            "build tools",
            "bazel",
            "cmake",
            "webpack",
            "esbuild",
            "goreleaser",
            "cli",
            "command line",
            "developer tools",
            "dependency management",
            "package manager",
            "npm",
            "构建",
            "工具链",
            "依赖管理",
            "开发者工具",
            "developer tooling",
        ),
    ),
    ("Git", ("github", "gitlab", "version control", "版本控制")),
    (
        "软件工程",
        (
            "software engineering",
            "engineering",
            "backend",
            "back-end",
            "php",
            "saas",
            "engineering culture",
            "code review",
            "refactoring",
            "technical debt",
            "feature flag",
            "工程",
            "工程文化",
            "团队协作",
            "代码审查",
            "代码评审",
            "重构",
            "技术债",
            "软件设计",
            "编程语言",
            "游戏开发",
            "内容审核",
            "open source",
        ),
    ),
    (
        "安全",
        (
            "security",
            "appsec",
            "infosec",
            "cybersecurity",
            "cryptography",
            "vulnerability",
            "compliance",
            "安全工程",
            "网络安全",
            "漏洞",
            "加密",
            "反欺诈",
            "合规",
            "隐私",
        ),
    ),
    (
        "权限与认证",
        (
            "auth",
            "authentication",
            "authorization",
            "oauth",
            "oauth2",
            "oidc",
            "jwt",
            "sso",
            "iam",
            "identity",
            "access control",
            "权限",
            "认证",
            "鉴权",
            "授权",
            "身份认证",
            "访问控制",
        ),
    ),
)


def _fold(value: str) -> str:
    return " ".join(value.split()).casefold()


def _compact(folded: str) -> str:
    return (
        folded.replace(" ", "")
        .replace("-", "")
        .replace("_", "")
        .replace(".", "")
    )


def _build_aliases() -> dict[str, str]:
    table: dict[str, str] = {}
    folded_owner: dict[str, str] = {}
    for target, aliases in _ALIASES_BY_TAG:
        if target not in CANONICAL_TAG_SET:
            raise ValueError(f"别名目标不在标准词表内: {target}")
        for alias in aliases:
            key = _fold(alias)
            if not key:
                raise ValueError(f"空别名指向 {target}")
            previous = table.get(alias)
            if previous is not None and previous != target:
                raise ValueError(f"别名 {alias!r} 同时指向 {previous} 和 {target}")
            owner = folded_owner.get(key)
            if owner is not None and owner != target:
                raise ValueError(
                    f"别名 {alias!r} 折叠后与指向 {owner} 的别名冲突"
                )
            table[alias] = target
            folded_owner[key] = target
    return table


TAG_ALIASES: dict[str, str] = _build_aliases()


def _unique_compact(pairs: list[tuple[str, str]], label: str) -> dict[str, str]:
    index: dict[str, str] = {}
    for folded, target in pairs:
        key = _compact(folded)
        current = index.get(key)
        if current is None:
            index[key] = target
            continue
        if current != target:
            raise ValueError(
                f"{label} 紧凑键 {key!r} 同时指向 {current} 和 {target}"
            )
    return index


_CANONICAL_BY_FOLD: dict[str, str] = {
    _fold(tag): tag for tag in CANONICAL_TAGS
}
_ALIAS_BY_FOLD: dict[str, str] = {}
for _alias, _target in TAG_ALIASES.items():
    _alias_fold = _fold(_alias)
    _canonical = _CANONICAL_BY_FOLD.get(_alias_fold)
    if _canonical is not None:
        if _canonical != _target:
            raise ValueError(
                f"别名 {_alias!r} 与标准标签 {_canonical} 冲突"
            )
        continue
    _ALIAS_BY_FOLD[_alias_fold] = _target

_CANONICAL_BY_COMPACT = _unique_compact(
    list(_CANONICAL_BY_FOLD.items()), "标准标签"
)
_ALIAS_BY_COMPACT = _unique_compact(
    list(_ALIAS_BY_FOLD.items()), "别名"
)
for _key, _target in list(_ALIAS_BY_COMPACT.items()):
    _canonical = _CANONICAL_BY_COMPACT.get(_key)
    if _canonical is None:
        continue
    if _canonical != _target:
        raise ValueError(
            f"别名紧凑键 {_key!r} 与标准标签 {_canonical} 冲突"
        )
    del _ALIAS_BY_COMPACT[_key]

if len(_CANONICAL_BY_FOLD) != len(CANONICAL_TAGS):
    raise ValueError("标准标签在折叠后出现重复")


def topic_resolution(raw: str) -> tuple[str | None, str]:
    """返回 ``(标准标签, 命中方式)``。

    命中方式为 ``canonical``、``alias``、``compact`` 或 ``unmapped``。
    """
    if not isinstance(raw, str):
        return None, "unmapped"
    folded = _fold(raw)
    if not folded:
        return None, "unmapped"
    canonical = _CANONICAL_BY_FOLD.get(folded)
    if canonical is not None:
        return canonical, "canonical"
    alias = _ALIAS_BY_FOLD.get(folded)
    if alias is not None:
        return alias, "alias"
    compacted = _compact(folded)
    canonical = _CANONICAL_BY_COMPACT.get(compacted)
    if canonical is not None:
        return canonical, "compact"
    alias = _ALIAS_BY_COMPACT.get(compacted)
    if alias is not None:
        return alias, "compact"
    return None, "unmapped"


def normalize_topics(
    raw_topics: Iterable[str], *, limit: int = 3
) -> tuple[str, ...]:
    """把原始标签归一到标准词表。

    词表外项丢弃，保序去重，最多保留 ``limit`` 个。单个字符串按一个标签处理。
    """
    if isinstance(raw_topics, str):
        raw_topics = (raw_topics,)
    if limit < 1:
        return ()
    chosen: list[str] = []
    seen: set[str] = set()
    for raw in raw_topics:
        if not isinstance(raw, str):
            continue
        canonical, _via = topic_resolution(raw)
        if canonical is None or canonical in seen:
            continue
        seen.add(canonical)
        chosen.append(canonical)
        if len(chosen) >= limit:
            break
    return tuple(chosen)


def format_taxonomy_for_prompt() -> str:
    """供判定提示词注入的完整词表。"""
    lines = [
        "受控标签词表（必须原样使用，禁止自造，禁止改写大小写、空格或中英文）：",
    ]
    for group, tags in CANONICAL_GROUPS:
        lines.append(f"- {group}：" + "、".join(tags))
    return "\n".join(lines)


_SLUG_OVERRIDES = {
    "C/C++": "cpp",
}
_SLUG_UNSAFE = re.compile(r"[^a-z0-9]+")


def slug_from_en_label(label: str) -> str:
    """英文展示名 → URL slug。与订阅路径 /tag/<slug> 共用。"""
    text = label.casefold().replace("&", " ").replace("/", " ").replace("+", " ")
    return _SLUG_UNSAFE.sub("-", text).strip("-")


def _build_tag_slugs() -> dict[str, str]:
    slugs: dict[str, str] = {}
    used: dict[str, str] = {}
    for tag in CANONICAL_TAGS:
        slug = _SLUG_OVERRIDES.get(tag) or slug_from_en_label(TAG_LABELS_EN[tag])
        if not slug or slug in used:
            raise ValueError(f"标签 slug 冲突或为空: {tag} -> {slug} ({used.get(slug)})")
        used[slug] = tag
        slugs[tag] = slug
    return slugs


TAG_SLUGS: dict[str, str] = _build_tag_slugs()
TAG_BY_SLUG: dict[str, str] = {slug: tag for tag, slug in TAG_SLUGS.items()}


def tag_slug(tag: str) -> str:
    """标准标签的稳定 slug。未知写法返回空字符串。"""
    if not isinstance(tag, str):
        return ""
    canonical, _via = topic_resolution(tag)
    key = canonical or tag
    return TAG_SLUGS.get(key, "")


def tag_label(tag: str, lang: str = "zh") -> str:
    """按语言取标准标签的展示名。未知写法原样返回。"""
    if not isinstance(tag, str):
        return ""
    canonical, _via = topic_resolution(tag)
    key = canonical or tag
    if str(lang).lower().startswith("en"):
        return TAG_LABELS_EN.get(key, key)
    if key in CANONICAL_TAG_SET:
        return key
    return tag


def resolve_tag_query(value: str) -> str | None:
    """把规范 key、中文名或英文展示名解析回标准标签。

    只做空白折叠和大小写归一，不走别名表。
    """
    if not isinstance(value, str):
        return None
    folded = _fold(value)
    if not folded:
        return None
    canonical = _CANONICAL_BY_FOLD.get(folded)
    if canonical is not None:
        return canonical
    for tag, label in TAG_LABELS_EN.items():
        if _fold(label) == folded:
            return tag
    return None


def _validate_english_labels() -> None:
    if set(TAG_LABELS_EN) != CANONICAL_TAG_SET:
        missing = [tag for tag in CANONICAL_TAGS if tag not in TAG_LABELS_EN]
        extra = [tag for tag in TAG_LABELS_EN if tag not in CANONICAL_TAG_SET]
        raise ValueError(
            f"英文标签名未覆盖标准词表 missing={missing} extra={extra}"
        )
    folded: dict[str, str] = {}
    for tag, label in TAG_LABELS_EN.items():
        if not isinstance(label, str) or not label.strip() or label != label.strip():
            raise ValueError(f"英文标签名空白: {tag}")
        key = _fold(label)
        owner = folded.get(key)
        if owner is not None:
            raise ValueError(f"英文标签名冲突: {label!r} -> {owner} / {tag}")
        folded[key] = tag
        canonical_owner = _CANONICAL_BY_FOLD.get(key)
        if canonical_owner is not None and canonical_owner != tag:
            raise ValueError(
                f"英文名 {label!r} 折叠后撞上标准标签 {canonical_owner}"
            )


_validate_english_labels()
