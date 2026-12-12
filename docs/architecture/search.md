# Search

How the search on this site and the `glassine-docs` command find text by keywords and
by meaning. The decision is [0011](../decisions/0011-semantic-search.md); the code and
the file format live in [GlassineOS/search](https://github.com/GlassineOS/search).

## Purpose

- Find a passage when the reader's words differ from the page's words, and still find
  exact terms such as `boot_b` or `mmcblk0p48`.
- Give coding agents and the device's tools the same search, with links they can cite.
- Stay cheap: no server, a few MB for a reader who searches, nothing for one who
  doesn't, and offline use from a cache.

## Design

```mermaid
flowchart LR
    P[Rendered pages] --> C[Chunks at headings]
    C --> B[BM25 index]
    C --> S[static vectors]
    C --> T[transformer vectors]
    B & S & T --> F[search/ on the site]
    F --> W[Search box: web worker, static]
    F --> G[glassine-docs: transformer or static]
```

**Build.** The docs build runs the MkDocs plugin `glassine-search`. It splits every
rendered page at its headings; a chunk's ID names its source, commit, page and heading
anchor (`docs@<commit>:docs/guides/qualcomm-boot-and-edl.md#3-enter-edl`; the page is
its path in the repository, folder included). The site also shows the documentation
folders of the public repositories listed in `search-sources.toml` as pages under
`components/` ([decision 0012](../decisions/0012-where-documentation-lives.md)), so they
are indexed as pages of the site. It then builds a BM25 keyword index and embeds each chunk twice:

| Profile | Model | Vectors | Used by |
|---|---|---|---|
| `static` | potion-base-8M (MIT): token lookup and average, as an int8 table | 256 sign bits + int8 copy | the site, the device's tools |
| `transformer` | bge-small-en-v1.5 (MIT), int8 ONNX | 384 int8 | coding agents |

The browser, the command and the build all embed with the same int8 table of the
static model, so a query and a chunk are embedded by the same arithmetic. The build
re-embeds only chunks whose text changed. Models are pinned by sha256 and downloaded
from a release of GlassineOS/search.

**Ranking.** BM25 and vector search each rank all chunks; reciprocal rank fusion
(`1 / (60 + rank)`, summed) merges the two lists. The static profile first picks the
100 nearest chunks by their sign bits, then rescores those with the int8 vectors. On
the site, the theme's own keyword search takes the place of BM25, and the 10 best
vector hits join its list.

**Site.** The plugin swaps the theme's search worker for its own, which runs the
theme's worker inside it: the search box, results, highlighting and keys stay the
theme's. Keyword results show at once. The first query also loads the static model
(8 MB, once per model change) and the vectors; from then on each result list is the
keyword list and the vector list fused, and sections that only the vectors find join
it. A page loads nothing extra but the worker (6 KB). Each page ends with related
pages, computed in the build from the static vectors.

**Command.** `glassine-docs search "<query>"` checks the site's `manifest.json` with
its ETag, downloads only files whose hash changed, and keeps everything in
`~/.cache/glassine/docs-search/`.

## Interfaces

- `https://docs.glassine.org/search/manifest.json` and the files it names: format
  version 2, specified in the search repository's `docs/format.md`.
- The command:

```sh
pip install "git+https://github.com/GlassineOS/search"
glassine-docs search "how do I get back into recovery" [--profile transformer|static] [-k N] [--json]
```

- The plugin's settings in `mkdocs.yml` (`related_profile`, `related_count`).

## Open questions

- The static model is 8 MB, most of it the int8 table; a 4-bit table would halve it.
- [Decision 0012](../decisions/0012-where-documentation-lives.md) puts the documentation
  folders of listed public repositories on the site. Repositories that have no
  documentation folder yet are not on it.
- Search quality is checked by hand on a few queries; there is no test set yet.
