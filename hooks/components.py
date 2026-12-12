"""MkDocs hook: other repositories' documentation folders as pages of this site.

Decision 0012: search-sources.toml lists public repositories with their documentation
folder and a pinned commit. This hook fetches each folder with the code of the search
plugin (glassine_docs.sources: git, no credentials, one checkout per commit in
.cache/glassine-search/sources, the same cache the plugin used to fill) and puts its
Markdown files into the site as generated pages:

  - URLs components/<repo>/<page>/, in the navigation as the section "Components";
    every repository gets an index page (the folder's index.md or README.md if it has
    one, else a generated list of its pages);
  - links between the folder's own files keep working; a link that leaves the folder
    (a spec, the README, source files) or points at a file this site does not carry
    becomes a GitHub URL at the pinned commit; images the pages use are copied;
  - each page shows a line "From GlassineOS/<repo> at <short commit>" (overrides/main.html,
    page.meta.gl_source), and page.edit_url points at the repository's main branch.

Because the pages are real pages, the search plugin indexes them as part of the site,
and the plugin's own `sources_file` is not set (it would index each page twice).
"""
import posixpath
import re
from pathlib import Path, PurePosixPath

from mkdocs.exceptions import PluginError
from mkdocs.structure.files import File

ROOT = Path(__file__).resolve().parent.parent
SOURCES_FILE = ROOT / "search-sources.toml"
CACHE = ROOT / ".cache" / "glassine-search" / "sources"
SECTION = "components"
TITLE = "Components"
GITHUB = "https://github.com/GlassineOS/{repo}"
IMAGES = {".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp"}
INDEX_NAMES = ("index.md", "README.md", "readme.md")

SCHEME = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
CODE_SPAN = re.compile(r"(`+)(?:(?!\1).)+?\1", re.S)
# [text](target "title") and ![alt](target); the target may be <...>
INLINE = re.compile(r"(\]\()(\s*)(<[^>\n]*>|[^()\s]*(?:\([^()\s]*\)[^()\s]*)*)")
REFDEF = re.compile(r"^( {0,3}\[[^\]\n]+\]:\s*)(<[^>\n]*>|\S+)", re.M)
HTML_ATTR = re.compile(r"""(\b(?:href|src)\s*=\s*)(["'])(.*?)\2""", re.I)

_state = {}  # src_uri -> {"repo", "commit", "rel", "folder"}; filled by on_files


def _sources():
    try:
        from glassine_docs import sources
    except ImportError as e:
        raise PluginError("components: needs the search package (pip install -r requirements-search.txt)") from e
    try:
        srcs = sources.load(SOURCES_FILE, reserved=("docs",))
        out = []
        for s in srcs:
            folder = sources.fetch(s, CACHE)
            files = sorted(p for p in folder.rglob("*")
                           if p.is_file() and not p.is_symlink()
                           and not any(part.startswith(".") for part in p.relative_to(folder).parts))
            if not any(p.suffix == ".md" for p in files):
                raise sources.SourceError(f"{s.repository} at {s.commit}: no .md files in {s.folder}/")
            out.append((s, folder, files))
        return out
    except sources.SourceError as e:
        raise PluginError(f"components: {e}") from e


def _code_ranges(text):
    """Character ranges of fenced code blocks and inline code spans, where links are text."""
    spans, pos, fence = [], 0, None
    for line in text.splitlines(keepends=True):
        m = FENCE.match(line)
        if fence is None and m:
            fence = (m.group(1)[0], len(m.group(1)), pos)
        elif fence is not None and m and m.group(1)[0] == fence[0] and len(m.group(1)) >= fence[1] \
                and line.strip() == m.group(1):
            spans.append((fence[2], pos + len(line)))
            fence = None
        pos += len(line)
    if fence is not None:
        spans.append((fence[2], pos))
    for m in CODE_SPAN.finditer(text):
        if not any(a <= m.start() < b for a, b in spans):
            spans.append(m.span())
    return spans


class _Links:
    """Rewrites the links of one page (target path relative to the page's own folder)."""

    def __init__(self, src, rel, folder_files, assets):
        self.src, self.rel = src, rel
        self.dir = posixpath.dirname(rel)
        self.files = folder_files  # set of paths inside the folder (posix)
        self.assets = assets       # filled: rel paths of images to copy
        self.base = GITHUB.format(repo=src.name)

    def github(self, repo_path, trailing):
        kind = "tree" if trailing or not repo_path else "blob"
        return f"{self.base}/{kind}/{self.src.commit}/{repo_path}".rstrip("/")

    def target(self, t):
        if not t or t.startswith(("#", "//")) or SCHEME.match(t):
            return t
        m = re.match(r"([^?#]*)([?#].*)?$", t)
        path, rest = m.group(1), m.group(2) or ""
        trailing = path.endswith("/")
        if path.startswith("/"):  # a path from the repository root, as GitHub reads it
            return self.github(posixpath.normpath(path.lstrip("/")), trailing) + rest
        inside = posixpath.normpath(posixpath.join(self.dir, path)) if path else self.rel
        if inside == ".." or inside.startswith("../"):
            repo_path = posixpath.normpath(posixpath.join(self.src.folder, inside))
            if repo_path.startswith(".."):
                repo_path = ""
            return self.github(repo_path, trailing) + rest
        if inside in self.files and not trailing:
            ext = PurePosixPath(inside).suffix
            if ext == ".md":
                return t
            if ext.lower() in IMAGES:
                self.assets.add(inside)
                return t
        if inside == self.rel:
            return t
        return self.github(posixpath.join(self.src.folder, inside), trailing) + rest

    def rewrite(self, text):
        ranges = _code_ranges(text)

        def skip(m):
            return any(a <= m.start() < b for a, b in ranges)

        def inline(m):
            if skip(m):
                return m.group(0)
            t = m.group(3)
            if t.startswith("<") and t.endswith(">"):
                return m.group(1) + m.group(2) + "<" + self.target(t[1:-1]) + ">"
            return m.group(1) + m.group(2) + self.target(t)

        def refdef(m):
            if skip(m):
                return m.group(0)
            t = m.group(2)
            if t.startswith("<") and t.endswith(">"):
                return m.group(1) + "<" + self.target(t[1:-1]) + ">"
            return m.group(1) + self.target(t)

        def attr(m):
            if skip(m):
                return m.group(0)
            return m.group(1) + m.group(2) + self.target(m.group(3)) + m.group(2)

        text = INLINE.sub(inline, text)
        text = REFDEF.sub(refdef, text)
        return HTML_ATTR.sub(attr, text)


def _title(text, fallback):
    in_fence = False
    for line in text.splitlines():
        if FENCE.match(line):
            in_fence = not in_fence
        elif not in_fence and line.startswith("# "):
            return re.sub(r"\s*#+\s*$", "", line[2:]).strip() or fallback
    return fallback


def _tree(entries):
    """Nested dict of the pages: {name: dict | file path}."""
    root = {}
    for src_uri, rel in entries:
        node = root
        parts = PurePosixPath(rel).parts
        for part in parts[:-1]:
            node = node.setdefault(part, {})
        node[parts[-1]] = src_uri
    return root


def _nav_items(node, index):
    """Navigation items for a folder level: its index first, then files, then folders."""
    items = []
    for name, v in sorted(node.items(), key=lambda kv: (isinstance(kv[1], dict), kv[0].lower())):
        if isinstance(v, dict):
            sub = _nav_items(v, None)
            # a folder's own index page becomes the section's first entry
            first = next((x for x in sub if isinstance(x, str) and x.endswith(("/index.md", "/README.md"))), None)
            if first:
                sub.remove(first)
                sub.insert(0, first)
            items.append({name: sub})
        elif v != index:
            items.append(v)
    return items


def on_config(config, **kw):
    srcs = _sources()
    _state.clear()
    _state["sources"] = srcs
    section = []
    for s, folder, files in srcs:
        rels = [p.relative_to(folder).as_posix() for p in files if p.suffix == ".md"]
        have = next((n for n in INDEX_NAMES if n in rels), None)
        entries = []
        for rel in rels:
            out = rel
            if posixpath.basename(rel) in ("README.md", "readme.md"):
                out = posixpath.join(posixpath.dirname(rel), "index.md")
                if out in rels:  # an index.md beside it wins
                    continue
            entries.append((f"{SECTION}/{s.name}/{out}", out))
        if not have:
            entries.append((f"{SECTION}/{s.name}/index.md", "index.md"))
        index = f"{SECTION}/{s.name}/index.md"
        items = _nav_items(_tree(entries), index)
        section.append({s.name: [index] + items})
    if config.nav is None:
        return config
    entry = {TITLE: [f"{SECTION}/index.md"] + section}
    # after Architecture, before the decisions
    pos = next((i for i, it in enumerate(config.nav)
                if isinstance(it, dict) and "Decisions" in it), len(config.nav))
    config.nav.insert(pos, entry)
    return config


def on_files(files, config, **kw):
    srcs = _state.get("sources", [])
    overview = []
    for s, folder, folder_files in srcs:
        known = {p.relative_to(folder).as_posix() for p in folder_files}
        assets, pages = set(), []
        have = next((n for n in INDEX_NAMES if n in known), None)
        for p in folder_files:
            rel = p.relative_to(folder).as_posix()
            if p.suffix != ".md":
                continue
            out = rel
            if posixpath.basename(rel) in ("README.md", "readme.md"):
                out = posixpath.join(posixpath.dirname(rel), "index.md")
                if out in known:
                    continue
            text = p.read_text(encoding="utf-8", errors="replace")
            body = _Links(s, rel, known, assets).rewrite(text)
            uri = f"{SECTION}/{s.name}/{out}"
            files.append(File.generated(config, uri, content=body))
            _state[uri] = {"repo": s.name, "commit": s.commit, "rel": rel, "folder": s.folder}
            pages.append((out, _title(text, PurePosixPath(rel).stem)))
        for rel in sorted(assets):
            uri = f"{SECTION}/{s.name}/{rel}"
            files.append(File.generated(config, uri, abs_src_path=str(folder / rel)))
        if not have:
            lines = [f"# {s.name}", "",
                     f"Documentation of [GlassineOS/{s.name}]({GITHUB.format(repo=s.name)}), "
                     f"its `{s.folder}/` folder at commit `{s.commit[:7]}`.", ""]
            for out, title in sorted(pages, key=lambda x: x[0].lower()):
                if out != "index.md":
                    lines.append(f"- [{title}]({out})")
            uri = f"{SECTION}/{s.name}/index.md"
            files.append(File.generated(config, uri, content="\n".join(lines) + "\n"))
            _state[uri] = {"repo": s.name, "commit": s.commit, "rel": None, "folder": s.folder}
        overview.append((s, len(pages)))
    lines = [f"# {TITLE}", "",
             "The documentation folders of GlassineOS repositories, each at a pinned commit. "
             "The repository owns exact names, flags and settings; "
             "this site owns the design and the reasons ([decision 0012](../decisions/0012-where-documentation-lives.md)). "
             "The pages are searched with the rest of the site.", ""]
    for s, n in overview:
        lines.append(f"- [**{s.name}**]({s.name}/index.md): {n} page{'s' if n != 1 else ''}, "
                     f"[GlassineOS/{s.name}]({GITHUB.format(repo=s.name)}) at `{s.commit[:7]}`")
    files.append(File.generated(config, f"{SECTION}/index.md", content="\n".join(lines) + "\n"))
    return files


def on_page_markdown(markdown, page, config, files, **kw):
    info = _state.get(page.file.src_uri)
    if not info:
        return markdown
    repo, commit = info["repo"], info["commit"]
    base = GITHUB.format(repo=repo)
    if info["rel"]:
        path = f"{info['folder']}/{info['rel']}"
        page.meta["gl_source"] = {
            "repo": f"GlassineOS/{repo}", "commit": commit[:7],
            "repo_url": base, "commit_url": f"{base}/tree/{commit}",
            "view_url": f"{base}/blob/{commit}/{path}", "edit_url": f"{base}/edit/main/{path}"}
        page.edit_url = f"{base}/edit/main/{path}"
    else:
        page.meta["gl_source"] = {
            "repo": f"GlassineOS/{repo}", "commit": commit[:7],
            "repo_url": base, "commit_url": f"{base}/tree/{commit}"}
        page.edit_url = None
    return markdown
