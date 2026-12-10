PUNCTUATION = set("()[]{},;:.@\\")

OPERATORS = set("+-*/%=<>!&|^~?")

MULTI = {
    "===",
    "!==",
    "<<=",
    ">>=",
    "...",
    "==",
    "!=",
    "<=",
    ">=",
    "&&",
    "||",
    "+=",
    "-=",
    "*=",
    "/=",
    "++",
    "--",
    ":=",
    "->",
    "=>",
    "::",
    "<<",
    ">>",
    "..",
    "**",
}

HASH_COMMENT = {"python", "ruby", "bash", "yaml", "toml", "r"}

SLASH_COMMENT = {
    "go",
    "javascript",
    "typescript",
    "rust",
    "c",
    "cpp",
    "java",
    "csharp",
    "kotlin",
    "swift",
}

DASH_COMMENT = {"sql", "lua"}

QUOTES = {'"', "'", "`"}
