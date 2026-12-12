# 0012 — Where documentation lives, and what this site shows of it

## Context

GlassineOS documentation sits in two kinds of place: this site and the code
repositories. [0009](0009-specs-and-acceptance.md) keeps specs per repository.
[0011](0011-semantic-search.md) leaves open whether all project knowledge moves into
this site, or the search index spans the repositories and links into each. More pages
are coming, and contributors need one rule for where a page belongs.

Two things pull apart. A reference for commands and settings goes stale unless it
changes in the same commit as the code. The reasons behind a design, and anything that
crosses repositories, have no single code repository to live in.

## Decision

- **In this repository:** cross-cutting and explanatory documentation: architecture,
  decisions, guides, device pages, dead ends.
- **In each code repository:** documentation that must change in the same commit as the
  code: README, build and usage notes, CLI and configuration reference, specs (per
  0009).
- **Where they meet:** the page here owns the design and the reasons. The repository owns
  exact names and flags, and the page links to it.
- **The site shows the documentation folders of listed public repositories as pages of
  its own; the files stay in their repositories.** The build fetches each listed folder
  at its pinned commit and renders its Markdown files as pages under
  `/components/<repo>/…`, in the navigation as the section Components (one section per
  repository). A repository's `index.md` or `README.md` in the folder is the section's
  first page; without one the build generates a list of the pages.
- **The pages are indexed with the rest of the site,** as pages of the site: one entry
  per page, results link to the rendered page, and `glassine-docs search` finds them
  too. Chunk IDs take the form `docs@<commit>:docs/components/<repo>/<page>#<anchor>`,
  with the commit of this repository.
- **Every such page says where it comes from:** a line "From GlassineOS/<repo> at
  `<short commit>`" with links to the repository, the pinned commit, the file at that
  commit and its edit page on the repository's main branch. Edits go to the repository,
  never to this site.
- **Links keep working.** Links between files of the folder stay links between pages;
  images the pages use are copied. A link that leaves the folder (a spec, the README,
  source files) or points at a file the site doesn't carry becomes a GitHub link at the
  pinned commit.
- **Repositories that are not public stay out,** per 0011 ("only published documentation
  goes in"). The build fetches each source without credentials, so a private entry fails
  the build; it is not skipped.
- **The list of sources is a file in this repository** that the build reads as its
  input. A weekly workflow moves each pin to the newest commit that changed the
  repository's documentation folder and merges that pull request once the site builds
  strictly and the docs and safety checks pass; a failure leaves it open for a person.
  Adding or removing a repository is a reviewed pull request.

### The sources file

`search-sources.toml` at the root of this repository, outside `docs/`, so the site
doesn't publish it as a page. Each `[[source]]` entry has three fields:

| Field | Meaning |
|---|---|
| `repository` | A public repository, as `GlassineOS/<name>` |
| `folder` | Its documentation folder, relative to the repository root |
| `commit` | The full commit to show; the weekly pin refresh moves it |

This entry is an illustration, not a source:

```toml
[[source]]
repository = "GlassineOS/example-repo"
folder = "docs"
commit = "<full 40-character commit>"
```

The hook `hooks/components.py` reads the file and fetches each folder with the fetch code
of the search package (`glassine_docs.sources`: git at the full commit, no credentials,
one checkout per commit in `.cache/glassine-search/sources`). The `glassine-search`
plugin gets no `sources_file`: it would index each page a second time. A repository
whose documentation folder has no `.md` files fails the build, so it is not listed until
it has one.

## Consequences

- One question places a page: must it change in the same commit as the code? Then it
  belongs to the code repository.
- No page moves because of this record.
- Pages from a repository are as old as its pinned commit, and trail the code until the
  pin moves.
- A README or spec outside a repository's documentation folder is not on the site; a
  README that sits in the folder is.
- The site builds with `--strict`. Pages from other repositories are checked like the
  site's own: a broken relative link in a pinned folder fails the build until the
  repository fixes it or the pin moves.
- Fetching and rendering is this repository's build step, not the search package's.
  The search package's source list
  ([GlassineOS/search#1](https://github.com/GlassineOS/search/issues/1), merged in
  [GlassineOS/search#3](https://github.com/GlassineOS/search/pull/3)) stays available
  for indexing without rendering, and the site doesn't use it.

## Status

Accepted 2026-11-14. The two questions that were open when it was proposed:

- **Where the list of sources lives, and what moves its pins:** in this repository, in
  the sources file above. The weekly pin refresh moves the pins once the checks pass.
- **Whether the website's search shows other repositories' results:** yes, as results
  of the pages the site renders from them.
