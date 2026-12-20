from dataclasses import dataclass
from datetime import date
from functools import cache
from pathlib import Path

import markdown

POSTS_DIR = Path(__file__).parent / 'posts'


@dataclass(frozen=True)
class Post:
    slug: str
    title: str
    date: date
    summary: str
    html: str


def parse(path: Path) -> Post | None:
    """Parse a post: `---` front matter (title, date, summary, draft) then Markdown."""

    _, meta, body = path.read_text().split('---', 2)
    fields = dict(line.split(':', 1) for line in meta.strip().splitlines())
    fields = {k.strip(): v.strip() for k, v in fields.items()}
    if fields.get('draft', '').split('#')[0].strip().lower() == 'true':
        return None
    html = markdown.markdown(body, extensions=['fenced_code', 'tables'])
    return Post(path.stem, fields['title'], date.fromisoformat(fields['date']), fields.get('summary', ''), html)


@cache
def _load(paths: tuple[tuple[Path, float], ...]) -> tuple[Post, ...]:
    posts = (parse(p) for p, _ in paths)
    return tuple(sorted((p for p in posts if p), key=lambda p: p.date, reverse=True))


def load_posts(posts_dir: Path = POSTS_DIR) -> tuple[Post, ...]:
    """Published posts, newest first. Re-parsed when any file is added, removed or edited."""

    return _load(tuple(sorted((p, p.stat().st_mtime) for p in posts_dir.glob('*.md'))))


def get_post(slug: str) -> Post | None:
    return next((p for p in load_posts() if p.slug == slug), None)
