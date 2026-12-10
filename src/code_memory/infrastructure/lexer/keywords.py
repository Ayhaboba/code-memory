def _words(text: str) -> frozenset[str]:
    return frozenset(text.split())


KEYWORDS = {
    "python": _words(
        "False None True and as assert async await break class continue def del elif else "
        "except finally for from global if import in is lambda nonlocal not or pass raise "
        "return self try while with yield"
    ),
    "go": _words(
        "any append bool break byte cap case chan const continue default defer else error false "
        "float64 for func go if import int int64 interface len make map new nil package range "
        "return rune select string struct switch true type var"
    ),
    "javascript": _words(
        "async await break case catch class const continue default do else export false finally "
        "for from function if import in instanceof let new null of return switch this throw "
        "true try typeof undefined var while yield"
    ),
    "rust": _words(
        "as async await break const continue crate dyn else enum extern false fn for if impl in "
        "let loop match mod move mut pub ref return self static struct super trait true type "
        "unsafe use where while"
    ),
    "c": _words(
        "NULL auto break case char const continue default do double else enum extern float for "
        "goto if int long return short signed sizeof static struct switch typedef union "
        "unsigned void volatile while"
    ),
    "cpp": _words(
        "auto bool break case catch char class const constexpr continue default delete do "
        "double else enum extern false float for if int long namespace new nullptr override "
        "private protected public return short signed sizeof static struct switch template this "
        "throw true try typedef typename union unsigned using virtual void while"
    ),
    "typescript": _words(
        "abstract any as async await break case catch class const continue declare default else "
        "enum export extends false finally for from function if implements import in infer "
        "interface is keyof let namespace never new null of private protected public readonly "
        "return switch this throw true try type typeof undefined unknown var void while"
    ),
    "java": _words(
        "abstract boolean break byte case catch char class continue default do double else enum "
        "extends false final finally float for if implements import instanceof int interface "
        "long new null package private protected public return short static super switch this "
        "throw throws true try void while"
    ),
    "sql": frozenset(
        {
            "ALL",
            "ALTER",
            "AND",
            "AS",
            "BETWEEN",
            "BY",
            "CASE",
            "CREATE",
            "DELETE",
            "DISTINCT",
            "DROP",
            "ELSE",
            "END",
            "FOREIGN",
            "FROM",
            "GROUP",
            "HAVING",
            "IN",
            "INDEX",
            "INSERT",
            "INTO",
            "IS NULL",
            "JOIN",
            "KEY",
            "LIKE",
            "LIMIT",
            "NOT",
            "OFFSET",
            "ON",
            "OR",
            "ORDER",
            "PRIMARY",
            "REFERENCES",
            "SELECT",
            "SET",
            "TABLE",
            "THEN",
            "UNION",
            "UPDATE",
            "VALUES",
            "WHEN",
            "WHERE",
        }
    ),
    "bash": _words(
        "alias awk case cat cd cp do done echo elif else esac exit export fi find for function "
        "grep if in local ls mkdir mv printf read return rm sed set source test then while "
        "xargs"
    ),
}
