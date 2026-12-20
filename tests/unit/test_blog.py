from pathlib import Path

from web.blog import load_posts


def _write(d: Path, name: str, front: str, body: str = '# Hi\n\n`code`') -> None:
    (d / f'{name}.md').write_text(f'---\n{front}\n---\n{body}')


def test_load_posts(tmp_path: Path) -> None:
    _write(tmp_path, 'old', 'title: Old\ndate: 2026-01-01')
    _write(tmp_path, 'new', 'title: New: a post\ndate: 2026-02-01\nsummary: S')
    _write(tmp_path, 'wip', 'title: WIP\ndate: 2026-03-01\ndraft: true  # hidden')

    posts = load_posts(tmp_path)
    assert [p.slug for p in posts] == ['new', 'old']
    assert posts[0].title == 'New: a post'
    assert '<code>code</code>' in posts[0].html


def test_load_posts_picks_up_new_files(tmp_path: Path) -> None:
    assert load_posts(tmp_path) == ()
    _write(tmp_path, 'a', 'title: A\ndate: 2026-01-01')
    assert [p.slug for p in load_posts(tmp_path)] == ['a']
